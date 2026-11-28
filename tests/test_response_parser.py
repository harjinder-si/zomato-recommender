"""Phase 3: ResponseParser accepts valid JSON and drops hallucinations."""

from __future__ import annotations

import pytest

from ai.response_parser import ParseError, ResponseParser
from domain.models import BudgetBand, Restaurant


def _candidates() -> list[Restaurant]:
    return [
        Restaurant(
            id="42",
            name="Example Bistro",
            location="Banashankari",
            cuisines=["Italian"],
            rating=4.2,
            cost_for_two=500.0,
            budget_band=BudgetBand.MEDIUM,
        ),
        Restaurant(
            id="7",
            name="Pasta House",
            location="Banashankari",
            cuisines=["Italian"],
            rating=4.5,
            cost_for_two=450.0,
            budget_band=BudgetBand.MEDIUM,
        ),
    ]


def test_parser_accepts_valid_json() -> None:
    raw = """
    {
      "summary": "Great Italian picks.",
      "recommendations": [
        {"id": "7", "name": "Pasta House", "rank": 1, "explanation": "Highest rating."},
        {"id": "42", "name": "Example Bistro", "rank": 2, "explanation": "Solid fit."}
      ]
    }
    """
    parsed = ResponseParser().parse(raw, _candidates())
    assert parsed.summary == "Great Italian picks."
    assert [r.id for r in parsed.recommendations] == ["7", "42"]


def test_parser_strips_markdown_fence_and_skips_unknown() -> None:
    raw = """```json
    {
      "summary": "Mixed",
      "recommendations": [
        {"id": "999", "name": "Hallucinated Cafe", "rank": 1, "explanation": "Nope"},
        {"id": "42", "name": "Wrong Name From LLM", "rank": 2, "explanation": "Real one"}
      ]
    }
    ```"""
    parsed = ResponseParser().parse(raw, _candidates())
    assert [r.id for r in parsed.recommendations] == ["42"]
    assert parsed.recommendations[0].name == "Example Bistro"


def test_parser_rejects_when_all_unknown() -> None:
    raw = '{"summary":"x","recommendations":[{"id":"nope","rank":1,"explanation":"x"}]}'
    with pytest.raises(ParseError):
        ResponseParser().parse(raw, _candidates())


def test_parser_rejects_invalid_json() -> None:
    with pytest.raises(ParseError):
        ResponseParser().parse("not json at all", _candidates())
