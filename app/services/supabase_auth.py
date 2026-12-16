from dataclasses import dataclass
from typing import Optional
from uuid import UUID

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings


@dataclass(frozen=True)
class SupabaseSignupResult:
    """Result returned by Supabase Auth signup."""

    user_id: UUID
    email: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None


def sign_up_with_supabase(email: str, password: str) -> SupabaseSignupResult:
    """Create a user in Supabase Auth via /auth/v1/signup."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SUPABASE_URL and SUPABASE_ANON_KEY must be configured",
        )

    url = f"{settings.supabase_url.rstrip('/')}/auth/v1/signup"
    headers = {
        "apikey": settings.supabase_anon_key,
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(
            url,
            json={"email": email, "password": password},
            headers=headers,
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to reach Supabase Auth",
        ) from exc

    data = response.json() if response.content else {}

    if response.status_code >= 400:
        message = (
            data.get("msg")
            or data.get("error_description")
            or data.get("message")
            or "Supabase signup failed"
        )
        mapped_status = (
            status.HTTP_409_CONFLICT
            if "already registered" in message.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=mapped_status, detail=message)

    user_obj = data.get("user") if isinstance(data.get("user"), dict) else data
    raw_user_id = user_obj.get("id") if isinstance(user_obj, dict) else None
    if not raw_user_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unexpected response from Supabase Auth",
        )

    return SupabaseSignupResult(
        user_id=UUID(raw_user_id),
        email=(user_obj.get("email") or email).lower(),
        access_token=data.get("access_token"),
        refresh_token=data.get("refresh_token"),
        expires_in=data.get("expires_in"),
    )

