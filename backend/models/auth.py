"""Auth request/response models."""

from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str | None = None
    category: str | None = None
    gender: str | None = None
    district: str | None = None
    cutoff_mark: Decimal | None = None
    rank: int | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    user: dict
