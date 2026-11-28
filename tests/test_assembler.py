"""Phase 3: assembler preserves dataset facts over LLM-copied fields."""

from __future__ import annotations

from ai.assembler import RecommendationAssembler
from ai.response_parser import ParsedLlmRanking, ParsedRecommendation
from domain.models import BudgetBand, Restaurant


def test_assembler_uses_dataset_facts() -> None:
    candidates = [
        Restaurant(
            id="42",
            name="Example Bistro",
            location="Banashankari",
            cuisines=["Italian", "Cafe"],
            rating=4.2,
            cost_for_two=500.0,
            budget_band=BudgetBand.MEDIUM,
        )
    ]
    parsed = ParsedLlmRanking(
        summary="Nice pick",
        recommendations=[
            ParsedRecommendation(
                id="42",
                name="LLM Renamed Me",
                rank=1,
                explanation="Fits Italian prefs.",
            )
        ],
    )
    rows, summary = RecommendationAssembler().assemble(parsed, candidates, top_k=1)
    assert summary == "Nice pick"
    assert len(rows) == 1
    assert rows[0].name == "Example Bistro"
    assert rows[0].cuisines == ["Italian", "Cafe"]
    assert rows[0].rating == 4.2
    assert rows[0].cost_for_two == 500.0
    assert rows[0].explanation == "Fits Italian prefs."
