from datetime import datetime, timezone
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import SupabaseAuthUser, get_current_auth_user
from app.db.session import get_db
from app.models.chat import ChatMessage, Conversation
from app.models.user import User
from app.schemas.chat import (
    ChatMessageCreateRequest,
    ChatMessageResponse,
    ConversationDetailResponse,
    ConversationSummaryResponse,
)

router = APIRouter(prefix="/api/v1/chats", tags=["chats"])

PEER_COLORS = ["#EC4899", "#8B5CF6", "#0EA5E9", "#F59E0B", "#10B981"]


def _peer_display(
    convo: Conversation,
    me_id: UUID,
    peer: Optional[User],
) -> tuple[str, str, str]:
    if convo.is_anonymous:
        alias = convo.alias_b if convo.user_a_id == me_id else convo.alias_a
        name = alias or "Anonymous Match"
    else:
        name = (peer.full_name or peer.username) if peer else "Blushby Member"

    parts = [p for p in name.split() if p]
    initials = (
        "".join(p[0].upper() for p in parts[:2])
        if len(parts) >= 2
        else name[:2].upper()
    )
    color = PEER_COLORS[sum(ord(c) for c in name) % len(PEER_COLORS)]
    return name, initials, color


@router.get("", response_model=list[ConversationSummaryResponse])
def list_conversations(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ConversationSummaryResponse]:
    """List conversations for the authenticated user."""
    convos = list(
        db.scalars(
            select(Conversation)
            .where(
                or_(
                    Conversation.user_a_id == auth_user.user_id,
                    Conversation.user_b_id == auth_user.user_id,
                )
            )
            .order_by(Conversation.updated_at.desc())
        ).all()
    )
    if not convos:
        return []

    peer_ids = {
        c.user_b_id if c.user_a_id == auth_user.user_id else c.user_a_id
        for c in convos
    }
    peers = {
        u.id: u
        for u in db.scalars(select(User).where(User.id.in_(peer_ids))).all()
    }

    summaries: list[ConversationSummaryResponse] = []
    for convo in convos:
        peer_id = convo.user_b_id if convo.user_a_id == auth_user.user_id else convo.user_a_id
        peer_name, peer_initials, peer_color = _peer_display(
            convo, auth_user.user_id, peers.get(peer_id)
        )
        msgs = list(
            db.scalars(
                select(ChatMessage)
                .where(ChatMessage.conversation_id == convo.id)
                .order_by(ChatMessage.created_at.asc())
            ).all()
        )
        latest = msgs[-1] if msgs else None
        unread = sum(
            1 for m in msgs if m.sender_id != auth_user.user_id and not m.is_read
        )
        summaries.append(
            ConversationSummaryResponse(
                id=convo.id,
                peer_name=peer_name,
                peer_initials=peer_initials,
                peer_color=peer_color,
                is_anonymous=convo.is_anonymous,
                latest_message=latest.text if latest else "Say hello!",
                latest_at=latest.created_at if latest else convo.updated_at,
                unread_count=unread,
            )
        )

    return summaries


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: UUID,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ConversationDetailResponse:
    """Fetch messages in a conversation and mark incoming messages as read."""
    convo = db.scalar(select(Conversation).where(Conversation.id == conversation_id))
    if convo is None or auth_user.user_id not in (convo.user_a_id, convo.user_b_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    peer_id = convo.user_b_id if convo.user_a_id == auth_user.user_id else convo.user_a_id
    peer = db.scalar(select(User).where(User.id == peer_id))
    peer_name, peer_initials, peer_color = _peer_display(convo, auth_user.user_id, peer)

    msgs = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.conversation_id == convo.id)
            .order_by(ChatMessage.created_at.asc())
        ).all()
    )

    changed = False
    for msg in msgs:
        if msg.sender_id != auth_user.user_id and not msg.is_read:
            msg.is_read = True
            changed = True
    if changed:
        db.commit()

    return ConversationDetailResponse(
        id=convo.id,
        peer_name=peer_name,
        peer_initials=peer_initials,
        peer_color=peer_color,
        is_anonymous=convo.is_anonymous,
        messages=[
            ChatMessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                sender_id=m.sender_id,
                from_me=m.sender_id == auth_user.user_id,
                text=m.text,
                is_read=m.is_read,
                created_at=m.created_at,
            )
            for m in msgs
        ],
    )


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    conversation_id: UUID,
    payload: ChatMessageCreateRequest,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatMessageResponse:
    """Send a message in a conversation."""
    convo = db.scalar(select(Conversation).where(Conversation.id == conversation_id))
    if convo is None or auth_user.user_id not in (convo.user_a_id, convo.user_b_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    msg = ChatMessage(
        conversation_id=convo.id,
        sender_id=auth_user.user_id,
        text=payload.text.strip(),
        is_read=False,
    )
    convo.updated_at = datetime.now(timezone.utc)
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return ChatMessageResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_id=msg.sender_id,
        from_me=True,
        text=msg.text,
        is_read=msg.is_read,
        created_at=msg.created_at,
    )
