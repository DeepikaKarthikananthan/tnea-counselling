"""College-related HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from models.college import CollegeListResponse, CollegeSearchParams
from repositories.cutoff_repository import CutoffRepository
from services.college_service import CollegeService

router = APIRouter()
_college_service = CollegeService()
_cutoff_repo = CutoffRepository()


@router.get("", response_model=CollegeListResponse)
@router.get("/", response_model=CollegeListResponse, include_in_schema=False)
async def list_colleges(
    name: str | None = None,
    district: str | None = None,
    college_type: str | None = None,
    autonomous: bool | None = None,
    branch: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> CollegeListResponse:
    params = CollegeSearchParams(
        name=name,
        district=district,
        college_type=college_type,
        autonomous=autonomous,
        branch=branch,
        limit=limit,
        offset=offset,
    )
    return _college_service.search(params)


@router.get("/districts")
async def get_districts() -> dict[str, list[str]]:
    from repositories.college_repository import CollegeRepository

    districts = CollegeRepository().get_all_districts()
    return {"districts": districts}


@router.get("/search-suggestions")
async def search_suggestions(
    q: str = Query(..., min_length=1),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[str]:
    return _college_service.get_search_suggestions(q, limit)


@router.get("/compare")
async def compare_colleges(
    college1_id: str = Query(...),
    college2_id: str = Query(...),
    year: int = Query(..., ge=2020, le=2030),
    category: str = Query(default="OC"),
) -> dict:
    return _college_service.compare(college1_id, college2_id, year, category)


@router.get("/{college_id}")
async def get_college(college_id: str):
    try:
        return _college_service.get_detail(college_id)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{college_id}/cutoff-trend")
async def college_cutoff_trend(
    college_id: str,
    category: str = Query(default="OC"),
) -> list[dict]:
    return _cutoff_repo.get_cutoff_trend_for_college_by_id(college_id, category)
