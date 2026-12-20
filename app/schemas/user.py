from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class DeviceCreate(BaseModel):
    """Optional device details sent during onboarding or profile update."""

    device_id: str = Field(..., min_length=1, max_length=255)
    platform: Optional[str] = Field(default=None, max_length=32)
    push_token: Optional[str] = Field(default=None, max_length=512)


class UserProfileUpsertRequest(BaseModel):
    """Profile and friendship preferences submitted by an authenticated Supabase user."""

    username: str = Field(..., min_length=3, max_length=50)
    full_name: Optional[str] = Field(default=None, max_length=120)
    gender: Literal["male", "female", "other"]
    age: int = Field(..., ge=13, le=120)
    country: Optional[str] = Field(default=None, max_length=64)

    preferred_gender: Optional[Literal["male", "female", "any"]] = None
    preferred_age_min: Optional[int] = Field(default=None, ge=13, le=120)
    preferred_age_max: Optional[int] = Field(default=None, ge=13, le=120)
    preferred_countries: list[str] = Field(default_factory=list)
    avoided_countries: list[str] = Field(default_factory=list)
    bio: Optional[str] = Field(default=None, max_length=500)
    hobbies: list[str] = Field(default_factory=list)
    relationship_intent: Optional[str] = Field(default=None, max_length=120)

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
    bio: Optional[str] = None
    hobbies: list[str] = Field(default_factory=list)
    relationship_intent: Optional[str] = None
    coins_balance: int = 120
    hype_points: int = 0
    is_active: bool
    created_at: datetime

    @field_validator("hobbies", mode="before")
    @classmethod
    def _coerce_hobbies(cls, value: object) -> list[str]:
        return list(value) if isinstance(value, (list, tuple)) else []

    @field_validator("coins_balance", mode="before")
    @classmethod
    def _coerce_coins(cls, value: object) -> int:
        return 120 if value is None else int(value)

    @field_validator("hype_points", mode="before")
    @classmethod
    def _coerce_hype(cls, value: object) -> int:
        return 0 if value is None else int(value)


class AccountDeleteResponse(BaseModel):
    """Confirmation returned after deleting a user's account."""

    deleted: bool = True
    auth_deleted: bool

