from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import SupabaseAuthUser, get_current_auth_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import AccountDeleteResponse, UserProfileUpsertRequest, UserResponse
from app.services.device import upsert_user_device
from app.services.supabase_auth import delete_user_from_supabase

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Return the authenticated user's profile and matching preferences."""
    user = db.scalar(select(User).where(User.id == auth_user.user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found; complete onboarding first",
        )
    return user


@router.put("/me", response_model=UserResponse)
def upsert_my_profile(
    payload: UserProfileUpsertRequest,
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Create or update profile, matching preferences, and device for a Supabase user."""
    normalized_username = payload.username.strip()

    existing_username = db.scalar(
        select(User).where(
            User.username == normalized_username,
            User.id != auth_user.user_id,
        )
    )
    if existing_username is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )

    user = db.scalar(select(User).where(User.id == auth_user.user_id))
    if user is None:
        user = User(
            id=auth_user.user_id,
            email=auth_user.email.lower() if auth_user.email else None,
            username=normalized_username,
            full_name=payload.full_name,
            gender=payload.gender,
            age=payload.age,
            country=payload.country,
            preferred_gender=payload.preferred_gender,
            preferred_age_min=payload.preferred_age_min,
            preferred_age_max=payload.preferred_age_max,
            preferred_countries=payload.preferred_countries,
            avoided_countries=payload.avoided_countries,
            bio=payload.bio,
            hobbies=payload.hobbies,
            relationship_intent=payload.relationship_intent,
        )
        db.add(user)
    else:
        if auth_user.email:
            user.email = auth_user.email.lower()
        user.username = normalized_username
        user.full_name = payload.full_name
        user.gender = payload.gender
        user.age = payload.age
        user.country = payload.country
        user.preferred_gender = payload.preferred_gender
        user.preferred_age_min = payload.preferred_age_min
        user.preferred_age_max = payload.preferred_age_max
        user.preferred_countries = payload.preferred_countries
        user.avoided_countries = payload.avoided_countries
        user.bio = payload.bio
        user.hobbies = payload.hobbies
        user.relationship_intent = payload.relationship_intent

    db.flush()

    if payload.device is not None:
        upsert_user_device(db, user.id, payload.device)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/me", response_model=AccountDeleteResponse)
def delete_my_account(
    auth_user: Annotated[SupabaseAuthUser, Depends(get_current_auth_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AccountDeleteResponse:
    """Delete the authenticated user's profile, devices, and Supabase Auth account."""
    user = db.scalar(select(User).where(User.id == auth_user.user_id))
    auth_deleted = delete_user_from_supabase(auth_user.user_id)

    if user is None and not auth_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found",
        )

    if user is not None:
        db.delete(user)
        db.commit()

    return AccountDeleteResponse(deleted=True, auth_deleted=auth_deleted)

