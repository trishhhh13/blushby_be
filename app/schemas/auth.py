from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import DeviceCreate, UserProfileUpsertRequest, UserResponse


class SignupRequest(UserProfileUpsertRequest):
    """Signup payload combining Supabase credentials with profile and preferences."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class SignupResponse(BaseModel):
    """Response returned after successful Supabase Auth + profile signup."""

    user: UserResponse
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None
    token_type: str = "bearer"
    email_confirmation_required: bool


class LoginRequest(BaseModel):
    """Login payload using Supabase email/password and optional device metadata."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)
    device: Optional[DeviceCreate] = None


class LoginResponse(BaseModel):
    """Response returned after successful Supabase Auth login."""

    user: Optional[UserResponse] = None
    access_token: str
    refresh_token: str
    expires_in: Optional[int] = None
    token_type: str = "bearer"
    onboarding_required: bool
