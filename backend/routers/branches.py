"""Branch-related HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from core.supabase_client import get_supabase_client
from repositories.cutoff_repository import CutoffRepository

router = APIRouter()
_cutoffs = CutoffRepository()


@router.get("")
@router.get("/", include_in_schema=False)
async def list_branches(
    branch_group: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    try:
        query = get_supabase_client().table("branches").select("*").order("name")
        if branch_group:
            query = query.eq("branch_group", branch_group)
        result = query.limit(limit).execute()
        return result.data or []
    except Exception as exc:  # noqa: BLE001
        print(f"[branches] list_branches: {exc}")
        return []


@router.get("/search")
async def search_branches(
    q: str = Query(..., min_length=1),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[str]:
    try:
        result = (
            get_supabase_client()
            .table("branches")
            .select("name")
            .ilike("name", f"%{q.strip()}%")
            .order("name")
            .limit(limit)
            .execute()
        )
        return [r["name"] for r in result.data or [] if r.get("name")]
    except Exception as exc:  # noqa: BLE001
        print(f"[branches] search: {exc}")
        return []


@router.get("/compare")
async def compare_branches(
    branch1: str = Query(...),
    branch2: str = Query(...),
    college_name: str = Query(...),
    category: str = Query(...),
    year: int = Query(..., ge=2020, le=2030),
) -> dict:
    return _cutoffs.compare_two_branches_in_college(
        college_name, branch1, branch2, category, year
    )


@router.get("/{branch_id}/colleges")
async def branch_colleges(
    branch_id: str,
    year: int = Query(..., ge=2020, le=2030),
    category: str = Query(default="OC"),
    district: str | None = None,
) -> list[dict]:
    try:
        branch_res = (
            get_supabase_client()
            .table("branches")
            .select("name_normalized")
            .eq("id", branch_id)
            .limit(1)
            .execute()
        )
        if not branch_res.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found")
        norm = branch_res.data[0]["name_normalized"]
        if district:
            return _cutoffs.get_colleges_by_branch_and_district(norm, district, category, year)
        return _cutoffs.get_colleges_offering_branch(norm, year, category)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
