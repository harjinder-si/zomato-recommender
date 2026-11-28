"""Parse and validate structured LLM ranking JSON against candidates."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

from domain.models import Restaurant


class ParseError(ValueError):
    """Raised when LLM output cannot be parsed into a usable ranking."""


class ParsedRecommendation(BaseModel):
    id: str
    name: str | None = None
    rank: int | None = None
    explanation: str = ""

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, value: Any) -> str:
        if value is None:
            raise ValueError("id is required")
        return str(value).strip()

    @field_validator("explanation", mode="before")
    @classmethod
    def coerce_explanation(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()


class ParsedLlmRanking(BaseModel):
    summary: str | None = None
    recommendations: list[ParsedRecommendation] = Field(default_factory=list)

    @field_validator("summary", mode="before")
    @classmethod
    def clean_summary(cls, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None


_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def _extract_json_text(raw: str) -> str:
    text = raw.strip()
    if not text:
        raise ParseError("empty LLM response")

    fenced = _FENCE_RE.search(text)
    if fenced:
        return fenced.group(1).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    raise ParseError("no JSON object found in LLM response")


class ResponseParser:
    """Parse LLM JSON and drop hallucinated restaurants not in the candidate set."""

    def parse(self, raw: str, candidates: list[Restaurant]) -> ParsedLlmRanking:
        by_id = {c.id: c for c in candidates}
        by_name = {c.name.casefold(): c for c in candidates}

        try:
            payload = json.loads(_extract_json_text(raw))
        except json.JSONDecodeError as exc:
            raise ParseError(f"invalid JSON: {exc}") from exc

        if not isinstance(payload, dict):
            raise ParseError("LLM JSON root must be an object")

        try:
            parsed = ParsedLlmRanking.model_validate(payload)
        except ValidationError as exc:
            raise ParseError(f"LLM JSON schema mismatch: {exc}") from exc

        kept: list[ParsedRecommendation] = []
        seen_ids: set[str] = set()
        for item in parsed.recommendations:
            restaurant = by_id.get(item.id)
            if restaurant is None and item.name:
                restaurant = by_name.get(item.name.casefold())
            if restaurant is None:
                continue
            if restaurant.id in seen_ids:
                continue
            seen_ids.add(restaurant.id)
            kept.append(
                ParsedRecommendation(
                    id=restaurant.id,
                    name=restaurant.name,
                    rank=item.rank,
                    explanation=item.explanation,
                )
            )

        if not kept and parsed.recommendations:
            raise ParseError("all LLM recommendations were unknown / hallucinated")

        # Stable order: explicit rank, else original order
        def sort_key(item: ParsedRecommendation, index: int) -> tuple[int, int]:
            rank = item.rank if item.rank is not None else 10_000 + index
            return (rank, index)

        ordered = [
            item
            for index, item in sorted(
                enumerate(kept), key=lambda pair: sort_key(pair[1], pair[0])
            )
        ]
        return ParsedLlmRanking(summary=parsed.summary, recommendations=ordered)
