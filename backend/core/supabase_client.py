"""Supabase client singleton (PostgREST + Auth admin via service role)."""

from threading import Lock
from typing import Optional

from supabase import Client, create_client

from core.config import get_settings

_client: Optional[Client] = None
_lock = Lock()


def get_supabase_client() -> Client:
    """
    Return a process-wide Supabase client using the service role key.
    The service role must only be used on the server — it bypasses Row Level Security.
    """
    global _client
    if _client is not None:
        return _client
    with _lock:
        if _client is not None:
            return _client
        settings = get_settings()
        _client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )
        return _client


def reset_supabase_client_for_tests() -> None:
    """Test helper: clear cached client."""
    global _client
    _client = None
