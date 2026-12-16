from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, UserDevice
from app.schemas.auth import SignupRequest, SignupResponse
from app.services.supabase_auth import sign_up_with_supabase

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    payload: SignupRequest,
    db: Annotated[Session, Depends(get_db)],
) -> SignupResponse:
    """Register a user via Supabase Auth and save profile, preferences, and device."""
    normalized_email = payload.email.lower()
    normalized_username = payload.username.strip()

    existing_email = db.scalar(select(User).where(User.email == normalized_email))
    if existing_email is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    existing_username = db.scalar(select(User).where(User.username == normalized_username))
    if existing_username is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )

    auth_result = sign_up_with_supabase(normalized_email, payload.password)

    user = User(
        id=auth_result.user_id,
        email=auth_result.email,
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
    )
    db.add(user)
    db.flush()

    if payload.device is not None:
        db.add(
            UserDevice(
                user_id=user.id,
                device_id=payload.device.device_id,
                platform=payload.device.platform,
                push_token=payload.device.push_token,
            )
        )

    db.commit()
    db.refresh(user)

    return SignupResponse(
        user=user,
        access_token=auth_result.access_token,
        refresh_token=auth_result.refresh_token,
        expires_in=auth_result.expires_in,
        email_confirmation_required=auth_result.access_token is None,
    )

