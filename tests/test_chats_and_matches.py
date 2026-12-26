from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import get_db
from app.main import app
from app.models.chat import ChatMessage, Conversation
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


class FakeChatSession:
    def __init__(
        self,
        users: list[User],
        conversations: Optional[list[Conversation]] = None,
        messages: Optional[list[ChatMessage]] = None,
    ) -> None:
        self.users = users
        self.conversations = conversations or []
        self.messages = messages or []

    def scalar(self, stmt: Any) -> Any:
        sql = str(stmt)
        params = stmt.compile().params
        if "FROM users" in sql:
            target_id = next(iter(params.values()), None)
            return next((u for u in self.users if u.id == target_id), None)
        if "FROM conversations" in sql:
            if "WHERE conversations.id" in sql:
                target_id = next(iter(params.values()), None)
                return next((c for c in self.conversations if c.id == target_id), None)
            vals = set(params.values())
            for c in self.conversations:
                if {c.user_a_id, c.user_b_id} == vals:
                    return c
            return None
        return None

    def scalars(self, stmt: Any) -> FakeScalarsResult:
        sql = str(stmt)
        params = stmt.compile().params
        if "FROM users" in sql:
            if "id IN" in sql:
                ids = next(iter(params.values()), [])
                return FakeScalarsResult([u for u in self.users if u.id in ids])
            me_id = params.get("id_1")
            return FakeScalarsResult(
                [u for u in self.users if u.id != me_id and u.is_active]
            )
        if "FROM conversations" in sql:
            uid = next(iter(params.values()), None)
            return FakeScalarsResult(
                [c for c in self.conversations if uid in (c.user_a_id, c.user_b_id)]
            )
        if "FROM chat_messages" in sql:
            cid = next(iter(params.values()), None)
            return FakeScalarsResult(
                [m for m in self.messages if m.conversation_id == cid]
            )
        return FakeScalarsResult([])

    def add(self, obj: Any) -> None:
        now = datetime.now(timezone.utc)
        if isinstance(obj, Conversation):
            if obj.id is None:
                obj.id = uuid4()
            if obj.created_at is None:
                obj.created_at = now
            if obj.updated_at is None:
                obj.updated_at = now
            self.conversations.append(obj)
        elif isinstance(obj, ChatMessage):
            if obj.id is None:
                obj.id = uuid4()
            if obj.created_at is None:
                obj.created_at = now
            self.messages.append(obj)

    def commit(self) -> None:
        return None

    def refresh(self, obj: Any) -> None:
        return None


def test_anonymous_match_and_chats_flow(monkeypatch: Any) -> None:
    secret = "test-supabase-jwt-secret-32-bytes-long!"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    get_settings.cache_clear()

    user_a = User(
        id=uuid4(),
        username="trish",
        full_name="Trishla",
        gender="female",
        age=22,
        country="India",
        preferred_gender="male",
        is_active=True,
    )
    user_b = User(
        id=uuid4(),
        username="kenji",
        full_name="Kenji",
        gender="male",
        age=24,
        country="Japan",
        bio="Night walks & matcha",
        is_active=True,
    )
    fake_db = FakeChatSession(users=[user_a, user_b])

    headers_a = {"Authorization": f"Bearer {_make_jwt(user_a.id, 'a@example.com', secret)}"}
    headers_b = {"Authorization": f"Bearer {_make_jwt(user_b.id, 'b@example.com', secret)}"}

    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)

        match_res = client.post("/api/v1/matches/find", headers=headers_a)
        assert match_res.status_code == 200
        match_data = match_res.json()
        assert match_data["city"] == "Japan"
        convo_id = match_data["conversation_id"]

        msg_res = client.post(
            f"/api/v1/chats/{convo_id}/messages",
            json={"text": "Hello from Anonymous Match!"},
            headers=headers_a,
        )
        assert msg_res.status_code == 201
        assert msg_res.json()["from_me"] is True

        list_b = client.get("/api/v1/chats", headers=headers_b)
        assert list_b.status_code == 200
        assert len(list_b.json()) == 1
        assert list_b.json()[0]["unread_count"] == 1
        assert list_b.json()[0]["is_anonymous"] is True

        detail_b = client.get(f"/api/v1/chats/{convo_id}", headers=headers_b)
        assert detail_b.status_code == 200
        assert len(detail_b.json()["messages"]) == 1
        assert detail_b.json()["messages"][0]["from_me"] is False

        list_b_after = client.get("/api/v1/chats", headers=headers_b)
        assert list_b_after.json()[0]["unread_count"] == 0
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
