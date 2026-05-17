"""Prediction / counselling simulation routes."""

from __future__ import annotations

from fastapi import APIRouter, Query

from models.predict import PredictionRequest, PredictionResponse
from repositories.cutoff_repository import CutoffRepository
from services.prediction_service import PredictionService

router = APIRouter()
_service = PredictionService()
_cutoffs = CutoffRepository()


@router.post("", response_model=PredictionResponse)
@router.post("/", response_model=PredictionResponse, include_in_schema=False)
async def predict(body: PredictionRequest) -> PredictionResponse:
    return _service.predict(body)


@router.get("/rank-to-cutoff")
async def rank_to_cutoff(
    rank: int = Query(..., ge=1),
    category: str = Query(...),
    year: int = Query(..., ge=2020, le=2030),
) -> dict:
    return _service.get_rank_to_cutoff(rank, category, year)


@router.get("/cutoff-to-rank")
async def cutoff_to_rank(
    cutoff_mark: float = Query(..., ge=0, le=200),
    category: str = Query(...),
    year: int = Query(..., ge=2020, le=2030),
) -> dict:
    return _service.get_cutoff_to_rank(cutoff_mark, category, year)


@router.get("/dropping-cutoffs")
async def dropping_cutoffs(
    category: str = Query(...),
    year_from: int = Query(..., ge=2020, le=2030),
    year_to: int = Query(..., ge=2020, le=2030),
) -> list[dict]:
    return _cutoffs.get_colleges_with_dropping_cutoff(category, year_from, year_to)
