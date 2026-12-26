import random
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import SupabaseAuthUser, get_current_auth_user
from app.db.session import get_db
from app.models.chat import Conversation
from app.models.user import User
from app.schemas.chat import MatchFindResponse

router = APIRouter(prefix="/api/v1/matches", tags=["matches"])

ANONYMOUS_ALIASES = [
    ("Midnight Tea", "MT", "#EC4899"),
    ("Velvet Sky", "VS", "#8B5CF6"),
    ("Cloud Nine", "CN", "#0EA5E9"),
    ("Rose Quartz", "RQ", "#F59E0B"),
    ("Starlight Echo", "SE", "#10B981"),
    ("Amber Dusk", "AD", "#F97316"),
]


def _pick_alias(seed_str: str) -> tuple[str, str, str]:
    idx = sum(ord(ch) for ch in seed_str) % len(ANONYMOUS_ALIASES)
    return ANONYMOUS_ALIASES[idx]


@router.post("/find", response_model=MatchFindResponse)
def find_anonymous_match(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MatchFindResponse:
    """Find an anonymous match respecting preferences and create/reuse a conversation."""
    me = db.scalar(select(User).where(User.id == auth_user.user_id))
    if me is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complete your profile before matching",
        )

    candidates = list(
        db.scalars(
            select(User).where(User.id != me.id, User.is_active.is_(True))
        ).all()
    )
    if not candidates:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No other active users available to match right now",
        )

    filtered = []
    for candidate in candidates:
        if me.preferred_gender and me.preferred_gender != "any":
            if candidate.gender != me.preferred_gender:
                continue
        if me.preferred_age_min is not None and candidate.age is not None:
            if candidate.age < me.preferred_age_min:
                continue
        if me.preferred_age_max is not None and candidate.age is not None:
            if candidate.age > me.preferred_age_max:
                continue
        if me.avoided_countries and candidate.country in me.avoided_countries:
            continue
        filtered.append(candidate)

    pool = filtered if filtered else candidates
    matched = random.choice(pool)

    existing = db.scalar(
        select(Conversation).where(
            or_(
                (Conversation.user_a_id == me.id) & (Conversation.user_b_id == matched.id),
                (Conversation.user_a_id == matched.id) & (Conversation.user_b_id == me.id),
            )
        )
    )

    alias_for_me, initials, color = _pick_alias(str(matched.id))
    alias_for_matched, _, _ = _pick_alias(str(me.id))

    if existing is None:
        existing = Conversation(
            user_a_id=me.id,
            user_b_id=matched.id,
            is_anonymous=True,
            alias_a=alias_for_matched,
            alias_b=alias_for_me,
        )
        db.add(existing)
        db.commit()
        db.refresh(existing)
    else:
        peer_alias = existing.alias_b if existing.user_a_id == me.id else existing.alias_a
        if peer_alias:
            alias_for_me = peer_alias

    return MatchFindResponse(
        conversation_id=existing.id,
        alias=alias_for_me,
        initials=initials,
        city=matched.country or "Around the World",
        vibe=matched.bio or "Ready for a meaningful anonymous conversation.",
        color=color,
    )
