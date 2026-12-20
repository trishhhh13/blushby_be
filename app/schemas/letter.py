from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LetterCreateRequest(BaseModel):
    """Payload to customize and send a letter via the Postman."""

    message: str = Field(..., min_length=1, max_length=1000)
    letter_color: str = Field(default="blush", max_length=32)
    envelope_color: str = Field(default="rose", max_length=32)
    shine_effect: Literal["none", "shimmer", "starlight", "iridescent"] = "shimmer"
    mood_stamp: str = Field(default="love", max_length=32)


class LetterPeerSummary(BaseModel):
    """Public summary of a letter's sender or recipient."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    full_name: Optional[str] = None
    country: Optional[str] = None
    bio: Optional[str] = None


class LetterResponse(BaseModel):
    """Letter representation returned by inbox and sent endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sender_id: UUID
    recipient_id: Optional[UUID] = None
    message: str
    letter_color: str
    envelope_color: str
    shine_effect: str
    mood_stamp: str
    status: str
    is_opened: bool
    created_at: datetime
    recalled_at: Optional[datetime] = None
    sender: Optional[LetterPeerSummary] = None
    recipient: Optional[LetterPeerSummary] = None


class LetterRecallResponse(BaseModel):
    """Result of attempting to recall a sent letter."""

    recalled: bool
    status: str
    detail: str
