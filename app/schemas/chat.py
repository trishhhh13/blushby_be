from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MatchFindResponse(BaseModel):
    """Result returned when spinning the globe for an anonymous match."""

    conversation_id: UUID
    alias: str
    initials: str
    city: str
    vibe: str
    color: str


class ChatMessageCreateRequest(BaseModel):
    """Payload to send a message inside an existing conversation."""

    text: str = Field(..., min_length=1, max_length=2000)


class ChatMessageResponse(BaseModel):
    """Serialized chat message."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    sender_id: UUID
    from_me: bool
    text: str
    is_read: bool
    created_at: datetime


class ConversationSummaryResponse(BaseModel):
    """Conversation list item for the Chats screen."""

    id: UUID
    peer_name: str
    peer_initials: str
    peer_color: str
    is_anonymous: bool
    latest_message: Optional[str] = None
    latest_at: Optional[datetime] = None
    unread_count: int = 0


class ConversationDetailResponse(BaseModel):
    """Full conversation with ordered messages."""

    id: UUID
    peer_name: str
    peer_initials: str
    peer_color: str
    is_anonymous: bool
    messages: list[ChatMessageResponse]
