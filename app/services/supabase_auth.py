from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import quote
from uuid import UUID

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings


@dataclass(frozen=True)
class SupabaseAuthResult:
    """Result returned by Supabase Auth signup or login."""

    user_id: UUID
    email: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None


def _post_supabase_auth(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SUPABASE_URL and SUPABASE_ANON_KEY must be configured",
        )

    url = f"{settings.supabase_url.rstrip('/')}{path}"
    headers = {
        "apikey": settings.supabase_anon_key,
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=10.0)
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
            or "Supabase authentication failed"
        )
        lowered = message.lower()
        if "already registered" in lowered:
            mapped_status = status.HTTP_409_CONFLICT
        elif "invalid login credentials" in lowered or response.status_code in (400, 401):
            mapped_status = (
                status.HTTP_401_UNAUTHORIZED
                if "invalid login" in lowered or response.status_code == 401
                else status.HTTP_400_BAD_REQUEST
            )
        else:
            mapped_status = status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=mapped_status, detail=message)

    return data


def _parse_auth_result(data: dict[str, Any], fallback_email: str) -> SupabaseAuthResult:
    user_obj = data.get("user") if isinstance(data.get("user"), dict) else data
    raw_user_id = user_obj.get("id") if isinstance(user_obj, dict) else None
    if not raw_user_id:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unexpected response from Supabase Auth",
        )

    return SupabaseAuthResult(
        user_id=UUID(raw_user_id),
        email=(user_obj.get("email") or fallback_email).lower(),
        access_token=data.get("access_token"),
        refresh_token=data.get("refresh_token"),
        expires_in=data.get("expires_in"),
    )


def sign_up_with_supabase(email: str, password: str) -> SupabaseAuthResult:
    """Create a user in Supabase Auth via /auth/v1/signup."""
    settings = get_settings()
    path = "/auth/v1/signup"
    if settings.auth_redirect_url:
        path = f"{path}?redirect_to={quote(settings.auth_redirect_url, safe='')}"
    data = _post_supabase_auth(
        path,
        {"email": email, "password": password},
    )
    return _parse_auth_result(data, email)


def sign_in_with_supabase(email: str, password: str) -> SupabaseAuthResult:
    """Authenticate a user in Supabase Auth via /auth/v1/token?grant_type=password."""
    data = _post_supabase_auth(
        "/auth/v1/token?grant_type=password",
        {"email": email, "password": password},
    )
    result = _parse_auth_result(data, email)
    if not result.access_token or not result.refresh_token:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth did not return session tokens",
        )
    return result


def delete_user_from_supabase(user_id: UUID) -> bool:
    """Delete a user from Supabase Auth if service role key is configured."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return False

    url = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users/{user_id}"
    headers = {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
    }

    try:
        response = httpx.delete(url, headers=headers, timeout=10.0)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to reach Supabase Auth",
        ) from exc

    if response.status_code == status.HTTP_404_NOT_FOUND:
        return False
    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to delete user from Supabase Auth",
        )
    return True
