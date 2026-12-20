from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import SupabaseAuthUser, get_current_auth_user
from app.db.session import get_db
from app.models.letter import Letter
from app.models.user import User
from app.schemas.letter import (
    LetterCreateRequest,
    LetterPeerSummary,
    LetterRecallResponse,
    LetterResponse,
)

router = APIRouter(prefix="/api/v1/letters", tags=["letters"])


def _to_response(letter: Letter, peer_map: dict[UUID, User]) -> LetterResponse:
    sender = peer_map.get(letter.sender_id)
    recipient = peer_map.get(letter.recipient_id) if letter.recipient_id else None
    return LetterResponse(
        id=letter.id,
        sender_id=letter.sender_id,
        recipient_id=letter.recipient_id,
        message=letter.message,
        letter_color=letter.letter_color,
        envelope_color=letter.envelope_color,
        shine_effect=letter.shine_effect,
        mood_stamp=letter.mood_stamp,
        status=letter.status,
        is_opened=letter.is_opened,
        created_at=letter.created_at,
        recalled_at=letter.recalled_at,
        sender=LetterPeerSummary.model_validate(sender) if sender else None,
        recipient=LetterPeerSummary.model_validate(recipient) if recipient else None,
    )


def _load_peer_map(db: Session, letters: list[Letter]) -> dict[UUID, User]:
    peer_ids: set[UUID] = set()
    for letter in letters:
        peer_ids.add(letter.sender_id)
        if letter.recipient_id is not None:
            peer_ids.add(letter.recipient_id)
    if not peer_ids:
        return {}
    users = db.scalars(select(User).where(User.id.in_(peer_ids))).all()
    return {user.id: user for user in users}


@router.post("", response_model=LetterResponse, status_code=status.HTTP_201_CREATED)
def send_letter(
    payload: LetterCreateRequest,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> LetterResponse:
    """Create a customized letter and hand it to the Postman for delivery."""
    sender = db.scalar(select(User).where(User.id == auth_user.user_id))
    if sender is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complete your profile before sending a letter",
        )

    candidates = db.scalars(
        select(User).where(User.id != sender.id, User.is_active.is_(True))
    ).all()
    recipient = candidates[0] if candidates else None

    letter = Letter(
        sender_id=sender.id,
        recipient_id=recipient.id if recipient else None,
        message=payload.message.strip(),
        letter_color=payload.letter_color,
        envelope_color=payload.envelope_color,
        shine_effect=payload.shine_effect,
        mood_stamp=payload.mood_stamp,
        status="in_transit",
        is_opened=False,
    )
    db.add(letter)
    db.commit()
    db.refresh(letter)

    peer_map = {sender.id: sender}
    if recipient is not None:
        peer_map[recipient.id] = recipient
    return _to_response(letter, peer_map)


@router.get("/inbox", response_model=list[LetterResponse])
def get_inbox_letters(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[LetterResponse]:
    """List letters delivered to the authenticated user (excluding recalled letters)."""
    letters = list(
        db.scalars(
            select(Letter)
            .where(
                Letter.recipient_id == auth_user.user_id,
                Letter.status != "recalled",
            )
            .order_by(Letter.created_at.desc())
        ).all()
    )
    peer_map = _load_peer_map(db, letters)
    return [_to_response(letter, peer_map) for letter in letters]


@router.get("/sent", response_model=list[LetterResponse])
def get_sent_letters(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[LetterResponse]:
    """List letters sent by the authenticated user with recipient profile summary."""
    letters = list(
        db.scalars(
            select(Letter)
            .where(Letter.sender_id == auth_user.user_id)
            .order_by(Letter.created_at.desc())
        ).all()
    )
    peer_map = _load_peer_map(db, letters)
    return [_to_response(letter, peer_map) for letter in letters]


@router.post("/{letter_id}/open", response_model=LetterResponse)
def open_inbox_letter(
    letter_id: UUID,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> LetterResponse:
    """Mark an incoming letter as opened by its recipient."""
    letter = db.scalar(select(Letter).where(Letter.id == letter_id))
    if letter is None or letter.recipient_id != auth_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Letter not found")
    if letter.status == "recalled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This letter was recalled by the sender",
        )

    letter.is_opened = True
    if letter.status == "in_transit":
        letter.status = "delivered"
    db.commit()
    db.refresh(letter)

    peer_map = _load_peer_map(db, [letter])
    return _to_response(letter, peer_map)


@router.post("/{letter_id}/recall", response_model=LetterRecallResponse)
def recall_sent_letter(
    letter_id: UUID,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> LetterRecallResponse:
    """Attempt to recall a sent letter if it has not yet been delivered."""
    letter = db.scalar(select(Letter).where(Letter.id == letter_id))
    if letter is None or letter.sender_id != auth_user.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Letter not found")

    if letter.status != "in_transit":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Letter has already been delivered or recalled and cannot be recalled.",
        )

    letter.status = "recalled"
    letter.recalled_at = datetime.now(timezone.utc)
    db.commit()

    return LetterRecallResponse(
        recalled=True,
        status=letter.status,
        detail="Letter recalled! Delivery was stopped before reaching the recipient.",
    )
