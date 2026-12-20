from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import get_db
from app.main import app
from app.models.letter import Letter
from app.models.user import User


def _make_jwt(user_id: UUID, email: str, secret: str) -> str:
    return jwt.encode(
        {"sub": str(user_id), "email": email, "aud": "authenticated"},
        secret,
        algorithm="HS256",
    )


class FakeScalarsResult:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def all(self) -> list[Any]:
        return self._items


class FakeLettersSession:
    def __init__(self, users: list[User], letters: Optional[list[Letter]] = None) -> None:
        self.users = users
        self.letters = letters or []

    def scalar(self, stmt: Any) -> Any:
        sql = str(stmt)
        params = stmt.compile().params
        if "FROM users" in sql:
            target_id = next(iter(params.values()), None)
            for user in self.users:
                if user.id == target_id:
                    return user
            return None
        if "FROM letters" in sql:
            target_id = next(iter(params.values()), None)
            for letter in self.letters:
                if letter.id == target_id:
                    return letter
            return None
        return None

    def scalars(self, stmt: Any) -> FakeScalarsResult:
        sql = str(stmt)
        params = stmt.compile().params
        if "FROM users" in sql:
            if "id IN" in sql:
                ids = next(iter(params.values()), [])
                return FakeScalarsResult([u for u in self.users if u.id in ids])
            sender_id = params.get("id_1")
            return FakeScalarsResult(
                [u for u in self.users if u.id != sender_id and u.is_active]
            )
        if "FROM letters" in sql:
            if "recipient_id" in sql:
                uid = params.get("recipient_id_1")
                return FakeScalarsResult(
                    [
                        l
                        for l in self.letters
                        if l.recipient_id == uid and l.status != "recalled"
                    ]
                )
            if "sender_id" in sql:
                uid = params.get("sender_id_1")
                return FakeScalarsResult([l for l in self.letters if l.sender_id == uid])
        return FakeScalarsResult([])

    def add(self, obj: Any) -> None:
        if isinstance(obj, Letter):
            if obj.id is None:
                obj.id = uuid4()
            if obj.created_at is None:
                obj.created_at = datetime.now(timezone.utc)
            self.letters.append(obj)

    def commit(self) -> None:
        return None

    def refresh(self, obj: Any) -> None:
        return None


def test_send_inbox_and_recall_letter(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    sender = User(
        id=uuid4(),
        username="sender_one",
        full_name="Sender One",
        gender="female",
        age=22,
        country="India",
        is_active=True,
    )
    recipient = User(
        id=uuid4(),
        username="recipient_two",
        full_name="Recipient Two",
        gender="male",
        age=24,
        country="Japan",
        bio="Love handwritten letters",
        is_active=True,
    )
    fake_db = FakeLettersSession(users=[sender, recipient])

    sender_headers = {"Authorization": f"Bearer {_make_jwt(sender.id, 's@example.com', secret)}"}
    recipient_headers = {
        "Authorization": f"Bearer {_make_jwt(recipient.id, 'r@example.com', secret)}"
    }

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)

        send_res = client.post(
            "/api/v1/letters",
            json={
                "message": "Hello from Blushby!",
                "letter_color": "blush",
                "envelope_color": "rose",
                "shine_effect": "shimmer",
                "mood_stamp": "love",
            },
            headers=sender_headers,
        )
        assert send_res.status_code == 201
        sent_data = send_res.json()
        assert sent_data["status"] == "in_transit"
        assert sent_data["recipient"]["username"] == "recipient_two"

        inbox_res = client.get("/api/v1/letters/inbox", headers=recipient_headers)
        assert inbox_res.status_code == 200
        assert len(inbox_res.json()) == 1

        recall_res = client.post(
            f"/api/v1/letters/{sent_data['id']}/recall", headers=sender_headers
        )
        assert recall_res.status_code == 200
        assert recall_res.json()["recalled"] is True

        inbox_after = client.get("/api/v1/letters/inbox", headers=recipient_headers)
        assert inbox_after.status_code == 200
        assert len(inbox_after.json()) == 0

        recall_again = client.post(
            f"/api/v1/letters/{sent_data['id']}/recall", headers=sender_headers
        )
        assert recall_again.status_code == 409
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
