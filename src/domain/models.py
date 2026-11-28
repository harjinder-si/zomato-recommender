"""Canonical domain models for restaurants and preference filtering."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class BudgetBand(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Restaurant(BaseModel):
    """Normalized restaurant record used across filtering and prompting."""

    id: str
    name: str
    location: str
    city: str | None = None
    address: str | None = None
    cuisines: list[str] = Field(default_factory=list)
    cost_for_two: float | None = None
    budget_band: BudgetBand | None = None
    rating: float | None = None
    votes: int | None = None
    rest_type: str | None = None
    dish_liked: str | None = None
    online_order: bool | None = None
    book_table: bool | None = None
    reviews_excerpt: str | None = None
    raw: dict[str, Any] | None = None

    @field_validator("cuisines", mode="before")
    @classmethod
    def ensure_cuisine_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return list(value)


class UserPreferences(BaseModel):
    """User preferences for hard filters and LLM soft ranking."""

    location: str
    budget: BudgetBand
    cuisine: str | None = None
    min_rating: float = Field(ge=0.0, le=5.0)
    additional_preferences: str | None = Field(default=None, max_length=500)
    top_k: int | None = Field(default=None, ge=1, le=100)

    @field_validator("location")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned

    @field_validator("cuisine", "additional_preferences")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class CandidateRestaurant(BaseModel):
    """Dataset facts shown in the Phase 2 shortlist (no AI explanation)."""

    id: str
    name: str
    location: str
    cuisines: list[str]
    rating: float | None
    cost_for_two: float | None
    budget_band: BudgetBand | None = None


class CandidateListResult(BaseModel):
    """Deterministic shortlist from hard filters (LLM disabled / Phase 2 path)."""

    mode: Literal["candidates"] = "candidates"
    preferences: UserPreferences
    total_matches: int
    returned: int
    top_k: int
    candidates: list[CandidateRestaurant]
    message: str | None = None


class RankedRecommendation(BaseModel):
    """One recommendation: dataset facts + optional AI explanation."""

    id: str
    name: str
    location: str
    cuisines: list[str]
    rating: float | None
    cost_for_two: float | None
    budget_band: BudgetBand | None = None
    rank: int
    explanation: str | None = None


class RecommendationResult(BaseModel):
    """Full recommend() response (AI-ranked or heuristic fallback)."""

    mode: Literal["ai", "fallback", "empty"]
    preferences: UserPreferences
    total_matches: int
    returned: int
    top_k: int
    recommendations: list[RankedRecommendation]
    summary: str | None = None
    message: str | None = None
