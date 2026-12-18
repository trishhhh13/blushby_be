from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class DeviceCreate(BaseModel):
    """Optional device details sent during onboarding or profile update."""

    device_id: str = Field(..., min_length=1, max_length=255)
    platform: Optional[str] = Field(default=None, max_length=32)
    push_token: Optional[str] = Field(default=None, max_length=512)


class UserProfileUpsertRequest(BaseModel):
    """Profile and friendship preferences submitted by an authenticated Supabase user."""

    username: str = Field(..., min_length=3, max_length=50)
    full_name: Optional[str] = Field(default=None, max_length=120)
    gender: Literal["boy", "girl", "other"]
    age: int = Field(..., ge=13, le=120)
    country: Optional[str] = Field(default=None, max_length=64)

    preferred_gender: Optional[Literal["boy", "girl", "any"]] = None
    preferred_age_min: Optional[int] = Field(default=None, ge=13, le=120)
    preferred_age_max: Optional[int] = Field(default=None, ge=13, le=120)
    preferred_countries: list[str] = Field(default_factory=list)
    avoided_countries: list[str] = Field(default_factory=list)

    device: Optional[DeviceCreate] = None

    @model_validator(mode="after")
    def validate_age_preference(self) -> "UserProfileUpsertRequest":
        if (
            self.preferred_age_min is not None
            and self.preferred_age_max is not None
            and self.preferred_age_min > self.preferred_age_max
        ):
            raise ValueError("preferred_age_min cannot be greater than preferred_age_max")
        return self


class UserResponse(BaseModel):
    """Public user profile returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: Optional[EmailStr] = None
    username: str
    full_name: Optional[str] = None
    gender: str
    age: int
    country: Optional[str] = None
    preferred_gender: Optional[str] = None
    preferred_age_min: Optional[int] = None
    preferred_age_max: Optional[int] = None
    preferred_countries: list[str]
    avoided_countries: list[str]
    is_active: bool
    created_at: datetime


class AccountDeleteResponse(BaseModel):
    """Confirmation returned after deleting a user's account."""

    deleted: bool = True
    auth_deleted: bool

