"""Data access for colleges and related joins."""

from __future__ import annotations

import re
from typing import Any

from supabase import Client

from core.supabase_client import get_supabase_client


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


class CollegeRepository:
    """PostgREST access patterns for colleges and college_branches."""

    @property
    def _client(self) -> Client:
        return get_supabase_client()

    def search_colleges(
        self,
        name: str | None = None,
        district: str | None = None,
        college_type: str | None = None,
        autonomous: bool | None = None,
        branch_name: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        try:
            query = self._client.table("colleges").select("*")
            if name:
                query = query.ilike("name", f"%{name.strip()}%")
            if district:
                query = query.ilike("district", f"%{district.strip()}%")
            if college_type:
                query = query.eq("college_type", college_type)
            if autonomous is not None:
                query = query.eq("autonomous", autonomous)

            if branch_name:
                branch_res = (
                    self._client.table("branches")
                    .select("id")
                    .ilike("name_normalized", f"%{_normalize(branch_name)}%")
                    .execute()
                )
                branch_ids = [r["id"] for r in branch_res.data or []]
                if not branch_ids:
                    return []
                link_res = (
                    self._client.table("college_branches")
                    .select("college_id")
                    .in_("branch_id", branch_ids)
                    .execute()
                )
                college_ids = list({r["college_id"] for r in link_res.data or []})
                if not college_ids:
                    return []
                query = query.in_("id", college_ids)

            result = query.order("name").range(offset, offset + limit - 1).execute()
            return result.data or []
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] search_colleges: {exc}")
            return []

    def get_college_by_id(self, college_id: str) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("colleges").select("*").eq("id", college_id).limit(1).execute()
            )
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] get_college_by_id: {exc}")
            return None

    def get_college_by_name_normalized(self, name_normalized: str) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("colleges")
                .select("*")
                .eq("name_normalized", _normalize(name_normalized))
                .limit(1)
                .execute()
            )
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] get_college_by_name_normalized: {exc}")
            return None

    def get_all_districts(self) -> list[str]:
        try:
            result = self._client.table("colleges").select("district").execute()
            districts = {
                str(r["district"]).strip()
                for r in result.data or []
                if r.get("district")
            }
            return sorted(districts)
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] get_all_districts: {exc}")
            return []

    def get_college_branches_with_fees(self, college_id: str) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("college_branches")
                .select("total_seats, fees_per_year, branches(name, short_name, branch_group)")
                .eq("college_id", college_id)
                .execute()
            )
            return [
                {
                    "branch_name": (r.get("branches") or {}).get("name"),
                    "short_name": (r.get("branches") or {}).get("short_name"),
                    "branch_group": (r.get("branches") or {}).get("branch_group"),
                    "total_seats": r.get("total_seats"),
                    "fees_per_year": r.get("fees_per_year"),
                }
                for r in result.data or []
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] get_college_branches_with_fees: {exc}")
            return []

    def get_all_colleges_count(self) -> int:
        try:
            result = self._client.table("colleges").select("id", count="exact").execute()
            return result.count or 0
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] get_all_colleges_count: {exc}")
            return 0

    def search_colleges_by_name_fuzzy(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("colleges")
                .select("id, name, district, college_type")
                .ilike("name", f"%{query.strip()}%")
                .order("name")
                .limit(limit)
                .execute()
            )
            return result.data or []
        except Exception as exc:  # noqa: BLE001
            print(f"[college_repository] search_colleges_by_name_fuzzy: {exc}")
            return []
