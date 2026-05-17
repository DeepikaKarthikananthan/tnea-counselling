"""Pydantic models for conversational AI endpoints."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    """Incoming chat turn from the web app."""

    session_id: str = Field(..., min_length=8)
    content: str = Field(..., min_length=1, max_length=8000)


class ChatMessageResponse(BaseModel):
    """Assistant reply plus optional structured citations."""

    session_id: str
    role: Literal["assistant"] = "assistant"
    content: str
    created_at: datetime


class ChatHistoryItem(BaseModel):
    """Row persisted in `chat_history`."""

    id: UUID
    user_id: UUID | None
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
