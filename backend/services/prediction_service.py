"""Prediction and eligibility orchestration."""

from __future__ import annotations

from decimal import Decimal

from models.predict import PredictionRequest, PredictionResponse
from repositories.cutoff_repository import CutoffRepository


class PredictionService:
    """Wraps cutoff/rank queries used by /api/predict routes."""

    def __init__(self, cutoff_repository: CutoffRepository | None = None) -> None:
        self._cutoffs = cutoff_repository or CutoffRepository()

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        """
        Main prediction: cutoff or rank → eligible colleges with optional filters.
        """
        year = request.year
        category = request.category
        estimated_cutoff: dict | None = None
        cutoff_float: float | None = None

        if request.cutoff_mark is not None:
            cutoff_float = float(request.cutoff_mark)
        elif request.rank is not None:
            estimated_cutoff = self._cutoffs.estimate_cutoff_from_rank(
                request.rank, category, year
            )
            cmin = estimated_cutoff.get("estimated_cutoff_min")
            cmax = estimated_cutoff.get("estimated_cutoff_max")
            if cmin is not None and cmax is not None:
                cutoff_float = (float(cmin) + float(cmax)) / 2
            elif cmin is not None:
                cutoff_float = float(cmin)
            elif cmax is not None:
                cutoff_float = float(cmax)
            else:
                results = self._cutoffs.get_eligible_colleges_by_rank(
                    request.rank, category, year
                )
                summary = self._generate_query_summary(request, len(results))
                return PredictionResponse(
                    results=results,
                    query_summary=summary,
                    estimated_cutoff=estimated_cutoff,
                )
        else:
            return PredictionResponse(
                results=[],
                query_summary="Provide either cutoff_mark or rank.",
            )

        if cutoff_float is None:
            return PredictionResponse(
                results=[],
                query_summary="Could not determine cutoff from input.",
                estimated_cutoff=estimated_cutoff,
            )

        results = self._cutoffs.get_eligible_colleges_by_cutoff(
            cutoff_float,
            category,
            year,
            district=request.district,
            branch_name=request.branch,
            gender=request.gender,
        )
        summary = self._generate_query_summary(request, len(results))
        return PredictionResponse(
            results=results,
            query_summary=summary,
            estimated_cutoff=estimated_cutoff,
        )

    def _generate_query_summary(self, request: PredictionRequest, result_count: int) -> str:
        parts = [
            f"Found {result_count} eligible colleges for {request.category} category",
        ]
        if request.cutoff_mark is not None:
            parts.append(f"with cutoff {float(request.cutoff_mark):.2f}")
        elif request.rank is not None:
            parts.append(f"with rank {request.rank}")
        if request.district:
            parts.append(f"in {request.district} district")
        if request.branch:
            parts.append(f"offering {request.branch} branch")
        parts.append(f"({request.year} data)")
        return " ".join(parts)

    def get_rank_to_cutoff(self, rank: int, category: str, year: int) -> dict:
        return self._cutoffs.estimate_cutoff_from_rank(rank, category, year)

    def get_cutoff_to_rank(self, cutoff_mark: float, category: str, year: int) -> dict:
        return self._cutoffs.estimate_rank_from_cutoff(cutoff_mark, category, year)
