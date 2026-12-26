"""Pydantic schemas for the assistant endpoints."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Task = Literal["ask", "plan", "code", "review", "test", "docs"]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    task: Task | None = Field(default=None, description="Leave empty to let the router choose")
    diff: str | None = Field(default=None, max_length=60000, description="Diff to review")

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be blank")
        return v.strip()


class Source(BaseModel):
    path: str
    start_line: int
    end_line: int


class ChatResponse(BaseModel):
    task: Task
    answer: str
    sources: list[Source]


class MessageResponse(BaseModel):
    role: str
    task: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
