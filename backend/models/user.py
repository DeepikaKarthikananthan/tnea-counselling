"""Pydantic models for user profiles."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserProfile(BaseModel):
    """Subset of columns safe to expose to the authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str | None = None
    phone: str | None = None
    category: str | None = None
    gender: str | None = None
    district: str | None = None
    cutoff_mark: Decimal | None = None
    rank: int | None = None
    preferred_branch: str | None = None
    role: str = Field(default="student")
    profile_photo_url: str | None = None
    created_at: datetime
    updated_at: datetime


class UserUpdate(BaseModel):
    """Editable profile fields."""

    full_name: str | None = None
    phone: str | None = None
    category: str | None = None
    gender: str | None = None
    district: str | None = None
    cutoff_mark: Decimal | None = None
    rank: int | None = None
    preferred_branch: str | None = None
