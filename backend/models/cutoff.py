"""Pydantic models for cutoff-related queries and responses."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CutoffFilter(BaseModel):
    """Common filter block reused by prediction endpoints."""

    year: int = Field(..., ge=2000, le=2100)
    category: str = Field(..., pattern="^(OC|BC|BCM|MBC|SC|ST|SCA)$")
    gender: str | None = Field(default=None, description="Boys | Girls | General")


class CutoffHistoryRow(BaseModel):
    """Single normalized cutoff record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    college_id: UUID
    branch_id: UUID
    year: int
    category: str
    gender: str | None
    cutoff_mark: Decimal | None
    total_allotted: int | None
    created_at: datetime


class EligibleCollegeResult(BaseModel):
    """Lightweight projection for eligibility lists."""

    college_id: UUID
    college_code: str
    college_name: str
    district: str | None
    branch_id: UUID | None = None
    branch_name: str | None = None
    closing_cutoff: Decimal | None = None
