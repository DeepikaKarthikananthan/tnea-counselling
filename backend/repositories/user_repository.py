"""Data access for public.users profile rows."""

from __future__ import annotations

from typing import Any

from supabase import Client

from core.supabase_client import get_supabase_client


class UserRepository:
    """CRUD helpers for users table (service role bypasses RLS)."""

    @property
    def _client(self) -> Client:
        return get_supabase_client()

    def find_by_id(self, user_id: str) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("users").select("*").eq("id", user_id).limit(1).execute()
            )
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[user_repository] find_by_id: {exc}")
            return None

    def create_profile(self, profile: dict[str, Any]) -> dict[str, Any] | None:
        try:
            result = self._client.table("users").insert(profile).execute()
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[user_repository] create_profile: {exc}")
            return None

    def update_profile(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("users").update(updates).eq("id", user_id).execute()
            )
            return result.data[0] if result.data else None
        except Exception as exc:  # noqa: BLE001
            print(f"[user_repository] update_profile: {exc}")
            return None
