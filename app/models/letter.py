import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Letter(Base):
    """Customized letter exchanged between users via the Postman."""

    __tablename__ = "letters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    recipient_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    letter_color: Mapped[str] = mapped_column(String(32), default="blush", nullable=False)
    envelope_color: Mapped[str] = mapped_column(String(32), default="rose", nullable=False)
    shine_effect: Mapped[str] = mapped_column(String(32), default="shimmer", nullable=False)
    mood_stamp: Mapped[str] = mapped_column(String(32), default="love", nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="in_transit", index=True, nullable=False
    )
    is_opened: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    recalled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
