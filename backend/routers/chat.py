"""Chat routes (skeleton; AI integration in a later phase)."""

from fastapi import APIRouter

router = APIRouter()


@router.post("/message")
async def post_message() -> dict[str, str]:
    return {}


@router.get("/history")
async def get_history() -> dict[str, str]:
    return {}
