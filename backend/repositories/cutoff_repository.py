"""Cutoff / rank query layer — 35 counselling query scenarios."""

from __future__ import annotations

import re
from collections import defaultdict
from statistics import mean
from typing import Any

from supabase import Client

from core.supabase_client import get_supabase_client

_CUTOFF_EMBED = (
    "cutoff_mark, year, category, gender, college_id, branch_id, "
    "colleges(name, district, college_type, name_normalized), "
    "branches(name, short_name, name_normalized, branch_group)"
)
_RANK_EMBED = (
    "last_rank, year, category, gender, college_id, branch_id, "
    "colleges(name, district, college_type, name_normalized), "
    "branches(name, short_name, name_normalized)"
)


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _college(row: dict[str, Any]) -> dict[str, Any]:
    return row.get("colleges") or {}


def _branch(row: dict[str, Any]) -> dict[str, Any]:
    return row.get("branches") or {}


def _shape_eligible(row: dict[str, Any]) -> dict[str, Any]:
    college = _college(row)
    branch = _branch(row)
    return {
        "college_name": college.get("name"),
        "branch_name": branch.get("name"),
        "cutoff_mark": row.get("cutoff_mark"),
        "district": college.get("district"),
        "college_type": college.get("college_type"),
        "short_name": branch.get("short_name"),
    }


class CutoffRepository:
    """PostgREST access for cutoff_history and rank_history analytical queries."""

    @property
    def _client(self) -> Client:
        return get_supabase_client()

    def _get_college_id(self, name_normalized: str) -> str | None:
        try:
            norm = _normalize(name_normalized)
            result = (
                self._client.table("colleges")
                .select("id")
                .eq("name_normalized", norm)
                .limit(1)
                .execute()
            )
            if result.data:
                return str(result.data[0]["id"])
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] _get_college_id: {exc}")
        return None

    def _get_college_ids_by_names(self, names: list[str]) -> dict[str, str]:
        mapping: dict[str, str] = {}
        try:
            norms = [_normalize(n) for n in names]
            result = (
                self._client.table("colleges")
                .select("id, name_normalized, name")
                .in_("name_normalized", norms)
                .execute()
            )
            for row in result.data or []:
                mapping[str(row["name_normalized"])] = str(row["id"])
                mapping[str(row.get("name", ""))] = str(row["id"])
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] _get_college_ids_by_names: {exc}")
        return mapping

    def _get_branch_id(self, branch_name_normalized: str) -> str | None:
        try:
            norm = _normalize(branch_name_normalized)
            result = (
                self._client.table("branches")
                .select("id")
                .eq("name_normalized", norm)
                .limit(1)
                .execute()
            )
            if result.data:
                return str(result.data[0]["id"])
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] _get_branch_id: {exc}")
        return None

    def _branch_ids_ilike(self, branch_name: str) -> list[str]:
        try:
            pattern = f"%{_normalize(branch_name)}%"
            result = (
                self._client.table("branches")
                .select("id")
                .ilike("name_normalized", pattern)
                .execute()
            )
            return [str(r["id"]) for r in result.data or []]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] _branch_ids_ilike: {exc}")
            return []

    # --- Methods 1–8: eligibility ---

    def get_eligible_colleges_by_cutoff(
        self,
        cutoff_mark: float,
        category: str,
        year: int,
        district: str | None = None,
        branch_name: str | None = None,
        gender: str = "General",
    ) -> list[dict[str, Any]]:
        try:
            query = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("category", category)
                .eq("year", year)
                .eq("gender", gender)
                .lte("cutoff_mark", cutoff_mark)
                .order("cutoff_mark", desc=True)
            )
            if branch_name:
                branch_ids = self._branch_ids_ilike(branch_name)
                if not branch_ids:
                    return []
                query = query.in_("branch_id", branch_ids)
            result = query.execute()
            rows = [_shape_eligible(r) for r in result.data or []]
            if district:
                d_lower = district.lower()
                rows = [r for r in rows if r.get("district") and d_lower in str(r["district"]).lower()]
            return rows
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_eligible_colleges_by_cutoff: {exc}")
            return []

    def get_branches_for_college_by_cutoff(
        self,
        college_name_normalized: str,
        cutoff_mark: float,
        category: str,
        year: int,
    ) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("college_id", college_id)
                .eq("category", category)
                .eq("year", year)
                .lte("cutoff_mark", cutoff_mark)
                .order("cutoff_mark", desc=True)
                .execute()
            )
            return [
                {
                    "branch_name": _branch(r).get("name"),
                    "cutoff_mark": r.get("cutoff_mark"),
                    "short_name": _branch(r).get("short_name"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_branches_for_college_by_cutoff: {exc}")
            return []

    def estimate_rank_from_cutoff(
        self, cutoff_mark: float, category: str, year: int
    ) -> dict[str, Any]:
        try:
            low = cutoff_mark - 2
            high = cutoff_mark + 2
            cutoffs = (
                self._client.table("cutoff_history")
                .select("college_id, branch_id, cutoff_mark")
                .eq("category", category)
                .eq("year", year)
                .gte("cutoff_mark", low)
                .lte("cutoff_mark", high)
                .execute()
            )
            ranks: list[int] = []
            for row in cutoffs.data or []:
                rank_row = (
                    self._client.table("rank_history")
                    .select("last_rank")
                    .eq("college_id", row["college_id"])
                    .eq("branch_id", row["branch_id"])
                    .eq("year", year)
                    .eq("category", category)
                    .limit(1)
                    .execute()
                )
                if rank_row.data and rank_row.data[0].get("last_rank") is not None:
                    ranks.append(int(rank_row.data[0]["last_rank"]))
            if not ranks:
                return {
                    "estimated_rank_min": None,
                    "estimated_rank_max": None,
                    "cutoff_mark": cutoff_mark,
                }
            return {
                "estimated_rank_min": min(ranks),
                "estimated_rank_max": max(ranks),
                "cutoff_mark": cutoff_mark,
            }
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] estimate_rank_from_cutoff: {exc}")
            return {"estimated_rank_min": None, "estimated_rank_max": None, "cutoff_mark": cutoff_mark}

    def get_cutoff_trend_by_mark_range(
        self, cutoff_mark: float, category: str, margin: float = 5.0
    ) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("cutoff_history")
                .select("cutoff_mark, year")
                .eq("category", category)
                .gte("cutoff_mark", cutoff_mark - margin)
                .lte("cutoff_mark", cutoff_mark + margin)
                .execute()
            )
            buckets: dict[int, list[float]] = defaultdict(list)
            for row in result.data or []:
                if row.get("cutoff_mark") is not None and row.get("year") is not None:
                    buckets[int(row["year"])].append(float(row["cutoff_mark"]))
            return [
                {"year": yr, "avg_cutoff": round(mean(vals), 2), "count": len(vals)}
                for yr, vals in sorted(buckets.items())
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_cutoff_trend_by_mark_range: {exc}")
            return []

    def get_eligible_colleges_by_category(
        self, cutoff_mark: float, category: str, year: int
    ) -> list[dict[str, Any]]:
        return self.get_eligible_colleges_by_cutoff(cutoff_mark, category, year)

    def get_eligible_colleges_by_gender(
        self, cutoff_mark: float, category: str, year: int, gender: str
    ) -> list[dict[str, Any]]:
        return self.get_eligible_colleges_by_cutoff(
            cutoff_mark, category, year, gender=gender
        )

    def get_eligible_colleges_by_district(
        self, cutoff_mark: float, category: str, year: int, district: str
    ) -> list[dict[str, Any]]:
        return self.get_eligible_colleges_by_cutoff(
            cutoff_mark, category, year, district=district
        )

    def get_eligible_colleges_by_branch(
        self, cutoff_mark: float, category: str, year: int, branch_name: str
    ) -> list[dict[str, Any]]:
        return self.get_eligible_colleges_by_cutoff(
            cutoff_mark, category, year, branch_name=branch_name
        )

    def get_colleges_with_dropping_cutoff(
        self, category: str, year_from: int, year_to: int
    ) -> list[dict[str, Any]]:
        try:
            result_from = (
                self._client.table("cutoff_history")
                .select(f"{_CUTOFF_EMBED}")
                .eq("category", category)
                .eq("year", year_from)
                .execute()
            )
            result_to = (
                self._client.table("cutoff_history")
                .select(f"{_CUTOFF_EMBED}")
                .eq("category", category)
                .eq("year", year_to)
                .execute()
            )
            index_from: dict[tuple[str, str], float] = {}
            meta_from: dict[tuple[str, str], dict[str, Any]] = {}
            for row in result_from.data or []:
                key = (str(row["college_id"]), str(row["branch_id"]))
                if row.get("cutoff_mark") is not None:
                    index_from[key] = float(row["cutoff_mark"])
                    meta_from[key] = row

            drops: list[dict[str, Any]] = []
            for row in result_to.data or []:
                key = (str(row["college_id"]), str(row["branch_id"]))
                if key not in index_from or row.get("cutoff_mark") is None:
                    continue
                cutoff_to = float(row["cutoff_mark"])
                cutoff_from = index_from[key]
                if cutoff_to < cutoff_from:
                    meta = meta_from[key]
                    drops.append(
                        {
                            "college_name": _college(meta).get("name"),
                            "branch_name": _branch(meta).get("name"),
                            "cutoff_year_from": cutoff_from,
                            "cutoff_year_to": cutoff_to,
                            "drop_amount": round(cutoff_from - cutoff_to, 2),
                        }
                    )
            return sorted(drops, key=lambda x: x["drop_amount"], reverse=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_colleges_with_dropping_cutoff: {exc}")
            return []

    def get_all_branches_for_college(
        self, college_name_normalized: str, year: int, category: str = "OC"
    ) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("college_id", college_id)
                .eq("year", year)
                .eq("category", category)
                .order("cutoff_mark", desc=True)
                .execute()
            )
            return [
                {
                    "branch_name": _branch(r).get("name"),
                    "short_name": _branch(r).get("short_name"),
                    "cutoff_mark": r.get("cutoff_mark"),
                    "branch_group": _branch(r).get("branch_group"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_all_branches_for_college: {exc}")
            return []

    def get_cutoff_trend_for_college(
        self, college_name_normalized: str, category: str = "OC"
    ) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("college_id", college_id)
                .eq("category", category)
                .order("year")
                .execute()
            )
            return [
                {
                    "branch_name": _branch(r).get("name"),
                    "year": r.get("year"),
                    "cutoff_mark": r.get("cutoff_mark"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_cutoff_trend_for_college: {exc}")
            return []

    def get_category_wise_cutoffs_for_college(
        self, college_name_normalized: str, year: int
    ) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("college_id", college_id)
                .eq("year", year)
                .execute()
            )
            pivot: dict[str, dict[str, Any]] = {}
            for row in result.data or []:
                branch_name = _branch(row).get("name") or "Unknown"
                if branch_name not in pivot:
                    pivot[branch_name] = {"branch_name": branch_name}
                cat = row.get("category")
                if cat:
                    pivot[branch_name][cat] = row.get("cutoff_mark")
            return list(pivot.values())
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_category_wise_cutoffs_for_college: {exc}")
            return []

    def get_cutoff_history_college_branch(
        self,
        college_name_normalized: str,
        branch_name_normalized: str,
        category: str = "OC",
    ) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        branch_id = self._get_branch_id(branch_name_normalized)
        if not college_id or not branch_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select("year, cutoff_mark")
                .eq("college_id", college_id)
                .eq("branch_id", branch_id)
                .eq("category", category)
                .order("year")
                .execute()
            )
            return [{"year": r["year"], "cutoff_mark": r.get("cutoff_mark")} for r in result.data or []]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_cutoff_history_college_branch: {exc}")
            return []

    def get_rank_range_for_college(
        self, college_name_normalized: str, year: int, category: str
    ) -> dict[str, Any]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return {}
        try:
            result = (
                self._client.table("rank_history")
                .select("last_rank, colleges(name)")
                .eq("college_id", college_id)
                .eq("year", year)
                .eq("category", category)
                .execute()
            )
            ranks = [int(r["last_rank"]) for r in result.data or [] if r.get("last_rank") is not None]
            college_name = None
            if result.data:
                college_name = (_college(result.data[0]) or {}).get("name")
            return {
                "college_name": college_name,
                "min_rank": min(ranks) if ranks else None,
                "max_rank": max(ranks) if ranks else None,
                "year": year,
                "category": category,
            }
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_rank_range_for_college: {exc}")
            return {}

    def get_college_details(self, college_name_normalized: str) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("colleges")
                .select("*")
                .eq("name_normalized", _normalize(college_name_normalized))
                .limit(1)
                .execute()
            )
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_college_details: {exc}")
            return None

    def get_college_branches_with_fees(self, college_name_normalized: str) -> list[dict[str, Any]]:
        college_id = self._get_college_id(college_name_normalized)
        if not college_id:
            return []
        try:
            result = (
                self._client.table("college_branches")
                .select("total_seats, fees_per_year, branches(name, short_name)")
                .eq("college_id", college_id)
                .execute()
            )
            return [
                {
                    "branch_name": (r.get("branches") or {}).get("name"),
                    "short_name": (r.get("branches") or {}).get("short_name"),
                    "total_seats": r.get("total_seats"),
                    "fees_per_year": r.get("fees_per_year"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_college_branches_with_fees: {exc}")
            return []

    def get_colleges_offering_branch(
        self, branch_name_normalized: str, year: int, category: str = "OC"
    ) -> list[dict[str, Any]]:
        branch_id = self._get_branch_id(branch_name_normalized)
        if not branch_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("branch_id", branch_id)
                .eq("year", year)
                .eq("category", category)
                .order("cutoff_mark", desc=True)
                .execute()
            )
            return [
                {
                    "college_name": _college(r).get("name"),
                    "district": _college(r).get("district"),
                    "cutoff_mark": r.get("cutoff_mark"),
                    "college_type": _college(r).get("college_type"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_colleges_offering_branch: {exc}")
            return []

    def get_colleges_by_branch_sorted_by_cutoff(
        self,
        branch_name_normalized: str,
        category: str,
        year: int,
        ascending: bool = True,
    ) -> list[dict[str, Any]]:
        rows = self.get_colleges_offering_branch(branch_name_normalized, year, category)
        return sorted(rows, key=lambda r: r.get("cutoff_mark") or 0, reverse=not ascending)

    def get_colleges_by_branch_and_district(
        self,
        branch_name_normalized: str,
        district: str,
        category: str,
        year: int,
    ) -> list[dict[str, Any]]:
        rows = self.get_colleges_offering_branch(branch_name_normalized, year, category)
        d_lower = district.lower()
        return [r for r in rows if r.get("district") and d_lower in str(r["district"]).lower()]

    def get_cutoff_trend_for_branch(
        self, branch_name_normalized: str, category: str = "OC"
    ) -> list[dict[str, Any]]:
        branch_id = self._get_branch_id(branch_name_normalized)
        if not branch_id:
            return []
        try:
            result = (
                self._client.table("cutoff_history")
                .select("cutoff_mark, year, college_id")
                .eq("branch_id", branch_id)
                .eq("category", category)
                .execute()
            )
            buckets: dict[int, list[float]] = defaultdict(list)
            colleges_per_year: dict[int, set[str]] = defaultdict(set)
            for row in result.data or []:
                if row.get("cutoff_mark") is None or row.get("year") is None:
                    continue
                yr = int(row["year"])
                buckets[yr].append(float(row["cutoff_mark"]))
                colleges_per_year[yr].add(str(row["college_id"]))
            out: list[dict[str, Any]] = []
            for yr in sorted(buckets):
                vals = buckets[yr]
                out.append(
                    {
                        "year": yr,
                        "avg_cutoff": round(mean(vals), 2),
                        "min_cutoff": min(vals),
                        "max_cutoff": max(vals),
                        "college_count": len(colleges_per_year[yr]),
                    }
                )
            return out
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_cutoff_trend_for_branch: {exc}")
            return []

    def get_lowest_cutoff_college_for_branch(
        self, branch_name_normalized: str, category: str, year: int
    ) -> dict[str, Any]:
        rows = self.get_colleges_by_branch_sorted_by_cutoff(
            branch_name_normalized, category, year, ascending=True
        )
        if not rows:
            return {}
        best = rows[0]
        return {
            "college_name": best.get("college_name"),
            "cutoff_mark": best.get("cutoff_mark"),
            "district": best.get("district"),
        }

    def compare_two_branches_in_college(
        self,
        college_name_normalized: str,
        branch1_normalized: str,
        branch2_normalized: str,
        category: str,
        year: int,
    ) -> dict[str, Any]:
        college_id = self._get_college_id(college_name_normalized)
        b1 = self._get_branch_id(branch1_normalized)
        b2 = self._get_branch_id(branch2_normalized)
        if not college_id or not b1 or not b2:
            return {}
        try:

            def _fetch(branch_id: str) -> dict[str, Any]:
                res = (
                    self._client.table("cutoff_history")
                    .select(_CUTOFF_EMBED)
                    .eq("college_id", college_id)
                    .eq("branch_id", branch_id)
                    .eq("category", category)
                    .eq("year", year)
                    .limit(1)
                    .execute()
                )
                if res.data:
                    row = res.data[0]
                    return {
                        "branch_name": _branch(row).get("name"),
                        "cutoff_mark": row.get("cutoff_mark"),
                        "short_name": _branch(row).get("short_name"),
                    }
                return {}

            return {"branch1": _fetch(b1), "branch2": _fetch(b2)}
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] compare_two_branches_in_college: {exc}")
            return {}

    def compare_two_colleges(
        self,
        college1_normalized: str,
        college2_normalized: str,
        year: int,
        category: str = "OC",
    ) -> dict[str, Any]:
        c1 = self.get_all_branches_for_college(college1_normalized, year, category)
        c2 = self.get_all_branches_for_college(college2_normalized, year, category)
        info1 = self.get_college_details(college1_normalized) or {}
        info2 = self.get_college_details(college2_normalized) or {}
        return {
            "college1_data": c1,
            "college2_data": c2,
            "college1_info": info1,
            "college2_info": info2,
        }

    def compare_branch_across_colleges(
        self,
        branch_name_normalized: str,
        college_names: list[str],
        category: str,
        year: int,
    ) -> list[dict[str, Any]]:
        branch_id = self._get_branch_id(branch_name_normalized)
        if not branch_id:
            return []
        id_map = self._get_college_ids_by_names(college_names)
        target_ids = set(id_map.values())
        try:
            result = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("branch_id", branch_id)
                .eq("year", year)
                .eq("category", category)
                .execute()
            )
            return [
                {
                    "college_name": _college(r).get("name"),
                    "cutoff_mark": r.get("cutoff_mark"),
                    "district": _college(r).get("district"),
                }
                for r in result.data or []
                if str(r.get("college_id")) in target_ids
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] compare_branch_across_colleges: {exc}")
            return []

    def compare_cutoff_trends_two_colleges(
        self,
        college1_normalized: str,
        college2_normalized: str,
        branch_name_normalized: str,
        category: str = "OC",
    ) -> list[dict[str, Any]]:
        c1_id = self._get_college_id(college1_normalized)
        c2_id = self._get_college_id(college2_normalized)
        b_id = self._get_branch_id(branch_name_normalized)
        if not c1_id or not c2_id or not b_id:
            return []
        try:

            def series(college_id: str) -> dict[int, float | None]:
                res = (
                    self._client.table("cutoff_history")
                    .select("year, cutoff_mark")
                    .eq("college_id", college_id)
                    .eq("branch_id", b_id)
                    .eq("category", category)
                    .execute()
                )
                return {int(r["year"]): r.get("cutoff_mark") for r in res.data or []}

            s1, s2 = series(c1_id), series(c2_id)
            years = sorted(set(s1) | set(s2))
            return [
                {
                    "year": yr,
                    "college1_cutoff": s1.get(yr),
                    "college2_cutoff": s2.get(yr),
                }
                for yr in years
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] compare_cutoff_trends_two_colleges: {exc}")
            return []

    def compare_category_cutoffs_college_branch(
        self, college_name_normalized: str, branch_name_normalized: str, year: int
    ) -> dict[str, Any]:
        college_id = self._get_college_id(college_name_normalized)
        branch_id = self._get_branch_id(branch_name_normalized)
        if not college_id or not branch_id:
            return {}
        try:
            result = (
                self._client.table("cutoff_history")
                .select("category, cutoff_mark")
                .eq("college_id", college_id)
                .eq("branch_id", branch_id)
                .eq("year", year)
                .execute()
            )
            out: dict[str, Any] = {}
            for row in result.data or []:
                cat = row.get("category")
                if cat:
                    out[cat] = row.get("cutoff_mark")
            return out
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] compare_category_cutoffs_college_branch: {exc}")
            return {}

    def compare_branch_availability_two_districts(
        self,
        branch_name_normalized: str,
        district1: str,
        district2: str,
        category: str,
        year: int,
    ) -> dict[str, Any]:
        all_rows = self.get_colleges_offering_branch(branch_name_normalized, year, category)
        d1_lower, d2_lower = district1.lower(), district2.lower()
        district1_colleges = [
            r for r in all_rows if r.get("district") and d1_lower in str(r["district"]).lower()
        ]
        district2_colleges = [
            r for r in all_rows if r.get("district") and d2_lower in str(r["district"]).lower()
        ]
        return {"district1_colleges": district1_colleges, "district2_colleges": district2_colleges}

    def estimate_cutoff_from_rank(self, rank: int, category: str, year: int) -> dict[str, Any]:
        try:
            ranks = (
                self._client.table("rank_history")
                .select("college_id, branch_id, last_rank")
                .eq("category", category)
                .eq("year", year)
                .gte("last_rank", rank - 500)
                .lte("last_rank", rank + 500)
                .execute()
            )
            cutoffs: list[float] = []
            for row in ranks.data or []:
                co = (
                    self._client.table("cutoff_history")
                    .select("cutoff_mark")
                    .eq("college_id", row["college_id"])
                    .eq("branch_id", row["branch_id"])
                    .eq("year", year)
                    .eq("category", category)
                    .limit(1)
                    .execute()
                )
                if co.data and co.data[0].get("cutoff_mark") is not None:
                    cutoffs.append(float(co.data[0]["cutoff_mark"]))
            if not cutoffs:
                return {
                    "estimated_cutoff_min": None,
                    "estimated_cutoff_max": None,
                    "rank": rank,
                }
            return {
                "estimated_cutoff_min": min(cutoffs),
                "estimated_cutoff_max": max(cutoffs),
                "rank": rank,
            }
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] estimate_cutoff_from_rank: {exc}")
            return {"estimated_cutoff_min": None, "estimated_cutoff_max": None, "rank": rank}

    def get_eligible_colleges_by_rank(
        self, rank: int, category: str, year: int
    ) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("rank_history")
                .select(_RANK_EMBED)
                .eq("category", category)
                .eq("year", year)
                .gte("last_rank", rank)
                .order("last_rank")
                .execute()
            )
            return [
                {
                    "college_name": _college(r).get("name"),
                    "branch_name": _branch(r).get("name"),
                    "last_rank": r.get("last_rank"),
                    "district": _college(r).get("district"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_eligible_colleges_by_rank: {exc}")
            return []

    def get_rank_cutoff_table(self, category: str, year: int) -> list[dict[str, Any]]:
        try:
            cutoffs = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("category", category)
                .eq("year", year)
                .order("cutoff_mark", desc=True)
                .execute()
            )
            table: list[dict[str, Any]] = []
            for row in cutoffs.data or []:
                rank_res = (
                    self._client.table("rank_history")
                    .select("last_rank")
                    .eq("college_id", row["college_id"])
                    .eq("branch_id", row["branch_id"])
                    .eq("year", year)
                    .eq("category", category)
                    .limit(1)
                    .execute()
                )
                last_rank = rank_res.data[0]["last_rank"] if rank_res.data else None
                table.append(
                    {
                        "college_name": _college(row).get("name"),
                        "branch_name": _branch(row).get("name"),
                        "cutoff_mark": row.get("cutoff_mark"),
                        "last_rank": last_rank,
                    }
                )
            return table
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_rank_cutoff_table: {exc}")
            return []

    def get_most_competitive_branches(
        self, year: int, category: str = "OC", limit: int = 10
    ) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("cutoff_history")
                .select("cutoff_mark, branches(name, branch_group)")
                .eq("year", year)
                .eq("category", category)
                .execute()
            )
            buckets: dict[str, list[float]] = defaultdict(list)
            meta: dict[str, dict[str, Any]] = {}
            for row in result.data or []:
                if row.get("cutoff_mark") is None:
                    continue
                name = (_branch(row) or {}).get("name") or "Unknown"
                buckets[name].append(float(row["cutoff_mark"]))
                meta[name] = _branch(row) or {}
            stats = [
                {
                    "branch_name": name,
                    "branch_group": meta[name].get("branch_group"),
                    "avg_cutoff": round(mean(vals), 2),
                    "max_cutoff": max(vals),
                    "college_count": len(vals),
                }
                for name, vals in buckets.items()
            ]
            return sorted(stats, key=lambda x: x["avg_cutoff"], reverse=True)[:limit]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_most_competitive_branches: {exc}")
            return []

    def get_least_competitive_branches(
        self, cutoff_mark: float, category: str, year: int
    ) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("cutoff_history")
                .select("cutoff_mark, branches(name)")
                .eq("year", year)
                .eq("category", category)
                .lte("cutoff_mark", cutoff_mark)
                .execute()
            )
            buckets: dict[str, list[float]] = defaultdict(list)
            for row in result.data or []:
                if row.get("cutoff_mark") is None:
                    continue
                name = (_branch(row) or {}).get("name") or "Unknown"
                buckets[name].append(float(row["cutoff_mark"]))
            stats = [
                {
                    "branch_name": name,
                    "avg_cutoff": round(mean(vals), 2),
                    "min_cutoff": min(vals),
                    "college_count": len(vals),
                }
                for name, vals in buckets.items()
            ]
            return sorted(stats, key=lambda x: x["avg_cutoff"])[:20]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_least_competitive_branches: {exc}")
            return []

    def get_district_wise_stats(self, year: int, category: str = "OC") -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("cutoff_history")
                .select("cutoff_mark, colleges(district)")
                .eq("year", year)
                .eq("category", category)
                .execute()
            )
            buckets: dict[str, list[float]] = defaultdict(list)
            colleges: dict[str, set[str]] = defaultdict(set)
            for row in result.data or []:
                district = (_college(row) or {}).get("district")
                if not district or row.get("cutoff_mark") is None:
                    continue
                buckets[district].append(float(row["cutoff_mark"]))
                colleges[district].add(str(row.get("college_id", district)))
            return [
                {
                    "district": dist,
                    "college_count": len(colleges[dist]),
                    "avg_cutoff": round(mean(vals), 2),
                    "min_cutoff": min(vals),
                    "max_cutoff": max(vals),
                }
                for dist, vals in sorted(buckets.items(), key=lambda x: x[0])
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_district_wise_stats: {exc}")
            return []

    def get_year_wise_cutoff_changes(
        self,
        category: str,
        year_from: int,
        year_to: int,
        branch_name: str | None = None,
    ) -> list[dict[str, Any]]:
        try:
            q_from = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("category", category)
                .eq("year", year_from)
            )
            q_to = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("category", category)
                .eq("year", year_to)
            )
            if branch_name:
                branch_ids = self._branch_ids_ilike(branch_name)
                if branch_ids:
                    q_from = q_from.in_("branch_id", branch_ids)
                    q_to = q_to.in_("branch_id", branch_ids)
            from_data = { (str(r["college_id"]), str(r["branch_id"])): r for r in q_from.execute().data or [] }
            changes: list[dict[str, Any]] = []
            for row in q_to.execute().data or []:
                key = (str(row["college_id"]), str(row["branch_id"]))
                if key not in from_data:
                    continue
                prev = from_data[key]
                if prev.get("cutoff_mark") is None or row.get("cutoff_mark") is None:
                    continue
                c_from = float(prev["cutoff_mark"])
                c_to = float(row["cutoff_mark"])
                changes.append(
                    {
                        "college_name": _college(prev).get("name"),
                        "branch_name": _branch(prev).get("name"),
                        "cutoff_from": c_from,
                        "cutoff_to": c_to,
                        "change": round(c_to - c_from, 2),
                    }
                )
            return sorted(changes, key=lambda x: abs(x["change"]), reverse=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_year_wise_cutoff_changes: {exc}")
            return []

    def get_category_cutoff_gap(
        self,
        branch_name_normalized: str | None,
        year: int,
        category1: str = "OC",
        category2: str = "SC",
    ) -> list[dict[str, Any]]:
        try:
            q1 = (
                self._client.table("cutoff_history")
                .select(_CUTOFF_EMBED)
                .eq("year", year)
                .eq("category", category1)
            )
            if branch_name_normalized:
                bid = self._get_branch_id(branch_name_normalized)
                if bid:
                    q1 = q1.eq("branch_id", bid)
            data1 = {
                (str(r["college_id"]), str(r["branch_id"])): r for r in q1.execute().data or []
            }
            q2 = (
                self._client.table("cutoff_history")
                .select("college_id, branch_id, cutoff_mark")
                .eq("year", year)
                .eq("category", category2)
            )
            if branch_name_normalized:
                bid = self._get_branch_id(branch_name_normalized)
                if bid:
                    q2 = q2.eq("branch_id", bid)
            gaps: list[dict[str, Any]] = []
            for row in q2.execute().data or []:
                key = (str(row["college_id"]), str(row["branch_id"]))
                if key not in data1:
                    continue
                r1 = data1[key]
                if r1.get("cutoff_mark") is None or row.get("cutoff_mark") is None:
                    continue
                c1 = float(r1["cutoff_mark"])
                c2 = float(row["cutoff_mark"])
                gaps.append(
                    {
                        "college_name": _college(r1).get("name"),
                        "branch_name": _branch(r1).get("name"),
                        "cat1_cutoff": c1,
                        "cat2_cutoff": c2,
                        "gap": round(c1 - c2, 2),
                    }
                )
            return sorted(gaps, key=lambda x: abs(x["gap"]), reverse=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_category_cutoff_gap: {exc}")
            return []

    def get_cutoff_trend_for_college_by_id(
        self, college_id: str, category: str = "OC"
    ) -> list[dict[str, Any]]:
        """Helper for routers that receive college UUID instead of normalized name."""
        try:
            result = (
                self._client.table("colleges")
                .select("name_normalized")
                .eq("id", college_id)
                .limit(1)
                .execute()
            )
            if not result.data:
                return []
            return self.get_cutoff_trend_for_college(result.data[0]["name_normalized"], category)
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] get_cutoff_trend_for_college_by_id: {exc}")
            return []

    def compare_two_colleges_by_id(
        self,
        college1_id: str,
        college2_id: str,
        year: int,
        category: str = "OC",
    ) -> dict[str, Any]:
        try:
            names: dict[str, str] = {}
            for cid in (college1_id, college2_id):
                res = (
                    self._client.table("colleges")
                    .select("name_normalized")
                    .eq("id", cid)
                    .limit(1)
                    .execute()
                )
                if res.data:
                    names[cid] = res.data[0]["name_normalized"]
            if len(names) < 2:
                return {}
            return self.compare_two_colleges(
                names[college1_id], names[college2_id], year, category
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[cutoff_repository] compare_two_colleges_by_id: {exc}")
            return {}
