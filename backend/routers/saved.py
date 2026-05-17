"""Saved colleges and predictions routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from core.supabase_client import get_supabase_client
from middleware.auth_middleware import get_current_user

router = APIRouter()


class SaveCollegeRequest(BaseModel):
    college_id: str
    notes: str | None = None


class SavePredictionRequest(BaseModel):
    query_type: str
    input_params: dict[str, Any] = Field(default_factory=dict)
    result_summary: list[Any] | dict[str, Any] = Field(default_factory=list)


@router.get("/colleges")
async def list_saved_colleges(current_user: dict = Depends(get_current_user)) -> list[dict]:
    try:
        result = (
            get_supabase_client()
            .table("saved_colleges")
            .select("*, colleges(*)")
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []
    except Exception as exc:  # noqa: BLE001
        print(f"[saved] list_colleges: {exc}")
        return []


@router.post("/colleges")
async def save_college(
    body: SaveCollegeRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    try:
        payload = {
            "user_id": current_user["id"],
            "college_id": body.college_id,
            "notes": body.notes,
        }
        result = get_supabase_client().table("saved_colleges").insert(payload).execute()
        if not result.data:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Save failed")
        return result.data[0]
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete("/colleges/{college_id}")
async def delete_saved_college(
    college_id: str,
    current_user: dict = Depends(get_current_user),
) -> dict[str, str]:
    try:
        get_supabase_client().table("saved_colleges").delete().eq(
            "user_id", current_user["id"]
        ).eq("college_id", college_id).execute()
        return {"message": "Removed"}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/predictions")
async def list_saved_predictions(
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    try:
        result = (
            get_supabase_client()
            .table("saved_predictions")
            .select("*")
            .eq("user_id", current_user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []
    except Exception as exc:  # noqa: BLE001
        print(f"[saved] list_predictions: {exc}")
        return []


@router.post("/predictions")
async def save_prediction(
    body: SavePredictionRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    try:
        summary = body.result_summary
        if isinstance(summary, list):
            summary_value: list | dict = summary
        else:
            summary_value = summary
        payload = {
            "user_id": current_user["id"],
            "query_type": body.query_type,
            "input_params": body.input_params,
            "result_summary": summary_value,
        }
        result = get_supabase_client().table("saved_predictions").insert(payload).execute()
        if not result.data:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Save failed")
        return result.data[0]
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
