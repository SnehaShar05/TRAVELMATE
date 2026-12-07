from typing import Any, Literal
from pydantic import BaseModel, Field


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class QueryRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="User's travel-related question"
    )
    history: list[ConversationTurn] = Field(default_factory=list, max_length=8)


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]]
    source_ids: list[str]
    live_data: dict[str, Any] = Field(default_factory=dict)