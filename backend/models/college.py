"""Pydantic models for college API contracts."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CollegeSearchParams(BaseModel):
    name: str | None = None
    district: str | None = None
    college_type: str | None = None
    autonomous: bool | None = None
    branch: str | None = None
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class CollegeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    name_normalized: str
    district: str | None = None
    college_type: str | None = None
    autonomous: bool | None = None
    naac_grade: str | None = None


class CollegeDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    name_normalized: str
    district: str | None = None
    college_type: str | None = None
    autonomous: bool | None = None
    naac_grade: str | None = None
    established_year: int | None = None
    address: str | None = None
    website: str | None = None
    phone: str | None = None
    hostel_available: bool | None = None
    placement_percentage: Decimal | None = None
    avg_package_lpa: Decimal | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    branches: list[dict] = Field(default_factory=list)
    category_cutoffs: list[dict] = Field(default_factory=list)
    cutoff_trend: list[dict] = Field(default_factory=list)


class CollegeListResponse(BaseModel):
    colleges: list[CollegeSummary]
    total: int
    limit: int
    offset: int
