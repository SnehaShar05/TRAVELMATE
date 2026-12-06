from typing import Any
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="User's travel-related question"
    )


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]]
    source_ids: list[str]
    live_data: dict[str, Any] = Field(default_factory=dict)