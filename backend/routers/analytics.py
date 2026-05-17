"""Analytics and aggregate reporting routes."""

from __future__ import annotations

from fastapi import APIRouter, Query

from repositories.cutoff_repository import CutoffRepository

router = APIRouter()
_cutoffs = CutoffRepository()


@router.get("/cutoff-trends")
async def cutoff_trends(
    branch_name: str = Query(...),
    category: str = Query(default="OC"),
) -> list[dict]:
    return _cutoffs.get_cutoff_trend_for_branch(branch_name, category)


@router.get("/branch-popularity")
async def branch_popularity(
    year: int = Query(..., ge=2020, le=2030),
    category: str = Query(default="OC"),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[dict]:
    return _cutoffs.get_most_competitive_branches(year, category, limit)


@router.get("/district-stats")
async def district_stats(
    year: int = Query(..., ge=2020, le=2030),
    category: str = Query(default="OC"),
) -> list[dict]:
    return _cutoffs.get_district_wise_stats(year, category)


@router.get("/category-gap")
async def category_gap(
    branch_name: str | None = Query(default=None),
    year: int = Query(..., ge=2020, le=2030),
    category1: str = Query(default="OC"),
    category2: str = Query(default="SC"),
) -> list[dict]:
    return _cutoffs.get_category_cutoff_gap(branch_name, year, category1, category2)


@router.get("/top-colleges")
async def top_colleges(
    year: int = Query(..., ge=2020, le=2030),
    category: str = Query(default="OC"),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[dict]:
    return _cutoffs.get_most_competitive_branches(year, category, limit)


@router.get("/year-changes")
async def year_changes(
    category: str = Query(...),
    year_from: int = Query(..., ge=2020, le=2030),
    year_to: int = Query(..., ge=2020, le=2030),
    branch_name: str | None = None,
) -> list[dict]:
    return _cutoffs.get_year_wise_cutoff_changes(category, year_from, year_to, branch_name)
