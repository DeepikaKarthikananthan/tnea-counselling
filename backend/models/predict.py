"""Pydantic models for prediction endpoints."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    cutoff_mark: Decimal | None = Field(default=None, ge=0, le=200)
    rank: int | None = Field(default=None, ge=1)
    year: int = Field(default=2025, ge=2020, le=2030)
    category: str = Field(default="OC", pattern="^(OC|BC|BCM|MBC|SC|ST|SCA)$")
    gender: str = Field(default="General")
    district: str | None = None
    branch: str | None = None


class PredictionResultItem(BaseModel):
    college_name: str | None = None
    branch_name: str | None = None
    cutoff_mark: float | None = None
    district: str | None = None
    college_type: str | None = None
    last_rank: int | None = None


class PredictionResponse(BaseModel):
    results: list[dict[str, Any]]
    query_summary: str
    estimated_cutoff: dict[str, Any] | None = None
