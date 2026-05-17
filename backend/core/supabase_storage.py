"""Supabase Storage helpers for profile photos and documents."""

from __future__ import annotations

import uuid

from supabase import Client

from core.supabase_client import get_supabase_client

PROFILE_PHOTOS_BUCKET = "profile-photos"
DOCUMENTS_BUCKET = "documents"


def _client() -> Client:
    return get_supabase_client()


def upload_file(
    file_bytes: bytes,
    filename: str,
    bucket: str,
    content_type: str = "application/octet-stream",
) -> str:
    """Upload a file to Supabase Storage and return the public URL."""
    storage = _client().storage.from_(bucket)
    storage.upload(
        path=filename,
        file=file_bytes,
        file_options={"content-type": content_type, "upsert": "true"},
    )
    return get_public_url(bucket, filename)


def get_public_url(bucket: str, filename: str) -> str:
    """Get the public URL of a file in Supabase Storage."""
    return _client().storage.from_(bucket).get_public_url(filename)


def delete_file(bucket: str, filename: str) -> bool:
    """Delete a file from Supabase Storage."""
    try:
        _client().storage.from_(bucket).remove([filename])
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[supabase_storage] delete failed: {exc}")
        return False


def unique_filename(original: str, prefix: str = "") -> str:
    """Build a collision-resistant storage path."""
    ext = original.rsplit(".", 1)[-1] if "." in original else "bin"
    token = uuid.uuid4().hex[:12]
    return f"{prefix}{token}.{ext}" if prefix else f"{token}.{ext}"
