from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from fastapi.testclient import TestClient

from app.api.routes import auth as auth_route
from app.db.session import get_db
from app.main import app
from app.models.user import User, UserDevice
from app.services.supabase_auth import SupabaseAuthResult


class FakeAuthSession:
    """Minimal in-memory session stub for testing /auth/signup and /auth/login."""

    def __init__(self) -> None:
        self.users: list[User] = []
        self.devices: list[UserDevice] = []
        self._pending: list[Any] = []

    def scalar(self, statement: Any) -> Any:
        compiled = statement.compile()
        params = compiled.params
        sql = str(compiled)

        if "FROM user_devices" in sql:
            vals = list(params.values())
            for dev in self.devices:
                if dev.user_id in vals and dev.device_id in vals:
                    return dev
            return None

        for value in params.values():
            for user in self.users:
                if user.id == value or user.email == value or user.username == value:
                    return user
        return None

    def add(self, obj: Any) -> None:
        self._pending.append(obj)

    def flush(self) -> None:
        for obj in self._pending:
            if isinstance(obj, (User, UserDevice)) and obj.id is None:
                obj.id = uuid4()
            if isinstance(obj, (User, UserDevice)):
                obj.is_active = True if obj.is_active is None else obj.is_active
                obj.created_at = obj.created_at or datetime.now(timezone.utc)
                obj.updated_at = datetime.now(timezone.utc)

    def commit(self) -> None:
        self.flush()
        for obj in self._pending:
            if isinstance(obj, User) and obj not in self.users:
                self.users.append(obj)
            elif isinstance(obj, UserDevice) and obj not in self.devices:
                self.devices.append(obj)
        self._pending.clear()

    def refresh(self, obj: Any) -> None:
        pass


def _valid_signup_payload() -> dict[str, Any]:
    return {
        "email": "Aarav@Example.com",
        "password": "StrongPassword123",
        "username": "aarav_13",
        "full_name": "Aarav Sharma",
        "gender": "male",
        "age": 22,
        "country": "IN",
        "preferred_gender": "female",
        "preferred_age_min": 19,
        "preferred_age_max": 25,
        "preferred_countries": ["IN", "AE"],
        "avoided_countries": ["XX"],
        "device": {
            "device_id": "iphone-uuid-123",
            "platform": "ios",
            "push_token": "apns-token-xyz",
        },
    }


def test_signup_with_supabase_session(monkeypatch: Any) -> None:
    supabase_uid = uuid4()
    monkeypatch.setattr(
        auth_route,
        "sign_up_with_supabase",
        lambda email, password: SupabaseAuthResult(
            user_id=supabase_uid,
            email=email,
            access_token="sb-access-token",
            refresh_token="sb-refresh-token",
            expires_in=3600,
        ),
    )

    fake_db = FakeAuthSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post("/api/v1/auth/signup", json=_valid_signup_payload())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    data = response.json()
    assert data["access_token"] == "sb-access-token"
    assert data["refresh_token"] == "sb-refresh-token"
    assert data["email_confirmation_required"] is False
    assert data["user"]["id"] == str(supabase_uid)
    assert data["user"]["email"] == "aarav@example.com"
    assert data["user"]["username"] == "aarav_13"
    assert data["user"]["preferred_gender"] == "female"
    assert data["user"]["preferred_countries"] == ["IN", "AE"]
    assert data["user"]["avoided_countries"] == ["XX"]
    assert len(fake_db.devices) == 1


def test_signup_with_email_confirmation_required(monkeypatch: Any) -> None:
    supabase_uid = uuid4()
    monkeypatch.setattr(
        auth_route,
        "sign_up_with_supabase",
        lambda email, password: SupabaseAuthResult(
            user_id=supabase_uid,
            email=email,
            access_token=None,
        ),
    )

    fake_db = FakeAuthSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post("/api/v1/auth/signup", json=_valid_signup_payload())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    data = response.json()
    assert data["access_token"] is None
    assert data["email_confirmation_required"] is True
    assert data["user"]["id"] == str(supabase_uid)


def test_signup_duplicate_username_skips_supabase(monkeypatch: Any) -> None:
    called = False

    def _fail_if_called(email: str, password: str) -> SupabaseAuthResult:
        nonlocal called
        called = True
        raise AssertionError("Supabase should not be called when username exists")

    monkeypatch.setattr(auth_route, "sign_up_with_supabase", _fail_if_called)

    fake_db = FakeAuthSession()
    fake_db.users.append(User(id=uuid4(), email="other@example.com", username="aarav_13"))
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post("/api/v1/auth/signup", json=_valid_signup_payload())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409
    assert response.json()["detail"] == "Username is already taken"
    assert called is False


def test_login_success_with_device(monkeypatch: Any) -> None:
    supabase_uid = uuid4()
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(
        auth_route,
        "sign_in_with_supabase",
        lambda email, password: SupabaseAuthResult(
            user_id=supabase_uid,
            email=email,
            access_token="sb-access-token",
            refresh_token="sb-refresh-token",
            expires_in=3600,
        ),
    )

    fake_db = FakeAuthSession()
    fake_db.users.append(
        User(
            id=supabase_uid,
            email="aarav@example.com",
            username="aarav_13",
            gender="male",
            age=22,
            preferred_countries=["IN"],
            avoided_countries=[],
            is_active=True,
            created_at=now,
            updated_at=now,
        )
    )
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "Aarav@Example.com",
                "password": "StrongPassword123",
                "device": {
                    "device_id": "iphone-uuid-123",
                    "platform": "ios",
                    "push_token": "apns-token-xyz",
                },
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] == "sb-access-token"
    assert data["refresh_token"] == "sb-refresh-token"
    assert data["onboarding_required"] is False
    assert data["user"]["username"] == "aarav_13"
    assert len(fake_db.devices) == 1
    assert fake_db.devices[0].device_id == "iphone-uuid-123"
    assert fake_db.devices[0].last_seen_at is not None


def test_login_onboarding_required_when_profile_missing(monkeypatch: Any) -> None:
    supabase_uid = uuid4()
    monkeypatch.setattr(
        auth_route,
        "sign_in_with_supabase",
        lambda email, password: SupabaseAuthResult(
            user_id=supabase_uid,
            email=email,
            access_token="sb-access-token",
            refresh_token="sb-refresh-token",
            expires_in=3600,
        ),
    )

    fake_db = FakeAuthSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "new@example.com", "password": "StrongPassword123"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] == "sb-access-token"
    assert data["user"] is None
    assert data["onboarding_required"] is True


def test_login_invalid_credentials(monkeypatch: Any) -> None:
    def _raise_invalid(email: str, password: str) -> SupabaseAuthResult:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials",
        )

    monkeypatch.setattr(auth_route, "sign_in_with_supabase", _raise_invalid)

    fake_db = FakeAuthSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "aarav@example.com", "password": "wrong"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid login credentials"


def test_login_inactive_user(monkeypatch: Any) -> None:
    supabase_uid = uuid4()
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(
        auth_route,
        "sign_in_with_supabase",
        lambda email, password: SupabaseAuthResult(
            user_id=supabase_uid,
            email=email,
            access_token="sb-access-token",
            refresh_token="sb-refresh-token",
            expires_in=3600,
        ),
    )

    fake_db = FakeAuthSession()
    fake_db.users.append(
        User(
            id=supabase_uid,
            email="aarav@example.com",
            username="aarav_13",
            gender="male",
            age=22,
            preferred_countries=[],
            avoided_countries=[],
            is_active=False,
            created_at=now,
            updated_at=now,
        )
    )
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "aarav@example.com", "password": "StrongPassword123"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"

