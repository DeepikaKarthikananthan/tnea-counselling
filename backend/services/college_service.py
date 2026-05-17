"""Domain logic for college listings and details."""

from __future__ import annotations

from fastapi import HTTPException, status

from models.college import (
    CollegeDetailResponse,
    CollegeListResponse,
    CollegeSearchParams,
    CollegeSummary,
)
from repositories.college_repository import CollegeRepository
from repositories.cutoff_repository import CutoffRepository


class CollegeService:
    """Coordinates repository calls and response shaping for college features."""

    def __init__(
        self,
        repository: CollegeRepository | None = None,
        cutoff_repository: CutoffRepository | None = None,
    ) -> None:
        self._repository = repository or CollegeRepository()
        self._cutoffs = cutoff_repository or CutoffRepository()

    def search(self, params: CollegeSearchParams) -> CollegeListResponse:
        rows = self._repository.search_colleges(
            name=params.name,
            district=params.district,
            college_type=params.college_type,
            autonomous=params.autonomous,
            branch_name=params.branch,
            limit=params.limit,
            offset=params.offset,
        )
        colleges = [
            CollegeSummary(
                id=row["id"],
                name=row["name"],
                name_normalized=row["name_normalized"],
                district=row.get("district"),
                college_type=row.get("college_type"),
                autonomous=row.get("autonomous"),
                naac_grade=row.get("naac_grade"),
            )
            for row in rows
        ]
        total = self._repository.get_all_colleges_count()
        return CollegeListResponse(
            colleges=colleges,
            total=total,
            limit=params.limit,
            offset=params.offset,
        )

    def get_detail(self, college_id: str) -> CollegeDetailResponse:
        row = self._repository.get_college_by_id(college_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="College not found")

        norm = row["name_normalized"]
        latest_year = 2025
        branches = self._repository.get_college_branches_with_fees(college_id)
        category_cutoffs = self._cutoffs.get_category_wise_cutoffs_for_college(norm, latest_year)
        trend = self._cutoffs.get_cutoff_trend_for_college(norm, "OC")
        trend_years = sorted({t["year"] for t in trend if t.get("year")}, reverse=True)[:3]
        trend_filtered = [t for t in trend if t.get("year") in trend_years]

        return CollegeDetailResponse(
            id=row["id"],
            name=row["name"],
            name_normalized=norm,
            district=row.get("district"),
            college_type=row.get("college_type"),
            autonomous=row.get("autonomous"),
            naac_grade=row.get("naac_grade"),
            established_year=row.get("established_year"),
            address=row.get("address"),
            website=row.get("website"),
            phone=row.get("phone"),
            hostel_available=row.get("hostel_available"),
            placement_percentage=row.get("placement_percentage"),
            avg_package_lpa=row.get("avg_package_lpa"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
            branches=branches,
            category_cutoffs=category_cutoffs,
            cutoff_trend=trend_filtered,
        )

    def compare(
        self, college1_id: str, college2_id: str, year: int, category: str
    ) -> dict:
        return self._cutoffs.compare_two_colleges_by_id(
            college1_id, college2_id, year, category
        )

    def get_search_suggestions(self, query: str, limit: int = 10) -> list[str]:
        rows = self._repository.search_colleges_by_name_fuzzy(query, limit)
        return [r["name"] for r in rows if r.get("name")]
