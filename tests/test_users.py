from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import get_db
from app.main import app
from app.models.user import User, UserDevice


class FakeSession:
    """Minimal in-memory session stub for testing user endpoints without a live DB."""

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

        if "users.id !=" in sql:
            for user in self.users:
                if (
                    user.username == params.get("username_1")
                    and user.id != params.get("id_1")
                ):
                    return user
            return None

        for value in params.values():
            for user in self.users:
                if user.id == value or user.username == value:
                    return user
        return None

    def add(self, obj: Any) -> None:
        self._pending.append(obj)

    def delete(self, obj: Any) -> None:
        if isinstance(obj, User) and obj in self.users:
            self.users.remove(obj)
            self.devices = [dev for dev in self.devices if dev.user_id != obj.id]

    def flush(self) -> None:
        for obj in self._pending:
            if isinstance(obj, (User, UserDevice)):
                if obj.id is None:
                    obj.id = uuid4()
                obj.is_active = True if obj.is_active is None else obj.is_active
                if obj.created_at is None:
                    obj.created_at = datetime.now(timezone.utc)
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


def _make_supabase_jwt(user_id: UUID, email: str, secret: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "aud": "authenticated",
        "exp": now + timedelta(minutes=30),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def _valid_profile_payload() -> dict[str, Any]:
    return {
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


def test_users_me_requires_auth() -> None:
    fake_db = FakeSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.get("/api/v1/users/me")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401


def test_upsert_and_get_my_profile(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    user_id = uuid4()
    token = _make_supabase_jwt(user_id, "Aarav@Example.com", secret)
    headers = {"Authorization": f"Bearer {token}"}

    fake_db = FakeSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        put_res = client.put(
            "/api/v1/users/me",
            json=_valid_profile_payload(),
            headers=headers,
        )
        get_res = client.get("/api/v1/users/me", headers=headers)
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert put_res.status_code == 200
    data = put_res.json()
    assert data["id"] == str(user_id)
    assert data["email"] == "aarav@example.com"
    assert data["username"] == "aarav_13"
    assert data["gender"] == "male"
    assert data["preferred_gender"] == "female"
    assert data["preferred_countries"] == ["IN", "AE"]
    assert data["avoided_countries"] == ["XX"]

    assert len(fake_db.devices) == 1
    assert fake_db.devices[0].device_id == "iphone-uuid-123"

    assert get_res.status_code == 200
    assert get_res.json()["username"] == "aarav_13"


def test_upsert_duplicate_username(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    other_user_id = uuid4()
    current_user_id = uuid4()
    token = _make_supabase_jwt(current_user_id, "new@example.com", secret)

    fake_db = FakeSession()
    fake_db.users.append(
        User(
            id=other_user_id,
            email="existing@example.com",
            username="aarav_13",
        )
    )
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.put(
            "/api/v1/users/me",
            json=_valid_profile_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert response.status_code == 409
    assert response.json()["detail"] == "Username is already taken"


def test_upsert_invalid_age_preference(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    token = _make_supabase_jwt(uuid4(), "aarav@example.com", secret)
    payload = _valid_profile_payload()
    payload["preferred_age_min"] = 28
    payload["preferred_age_max"] = 20

    fake_db = FakeSession()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.put(
            "/api/v1/users/me",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert response.status_code == 422


def test_delete_my_account_requires_auth() -> None:
    client = TestClient(app)
    response = client.delete("/api/v1/users/me")
    assert response.status_code == 401


def test_delete_my_account_success(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    get_settings.cache_clear()

    user_id = uuid4()
    token = _make_supabase_jwt(user_id, "aarav@example.com", secret)

    fake_db = FakeSession()
    fake_db.users.append(User(id=user_id, email="aarav@example.com", username="aarav_13"))
    fake_db.devices.append(UserDevice(user_id=user_id, device_id="iphone-uuid-123"))

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.delete(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.json() == {"deleted": True, "auth_deleted": False}
    assert fake_db.users == []
    assert fake_db.devices == []


def test_delete_my_account_with_supabase_admin(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    user_id = uuid4()
    token = _make_supabase_jwt(user_id, "aarav@example.com", secret)
    monkeypatch.setattr(
        "app.api.routes.users.delete_user_from_supabase",
        lambda uid: uid == user_id,
    )

    fake_db = FakeSession()
    fake_db.users.append(User(id=user_id, email="aarav@example.com", username="aarav_13"))

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.delete(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.json() == {"deleted": True, "auth_deleted": True}
    assert fake_db.users == []


def test_delete_my_account_not_found(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    get_settings.cache_clear()

    token = _make_supabase_jwt(uuid4(), "missing@example.com", secret)
    fake_db = FakeSession()

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        response = client.delete(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "User account not found"
