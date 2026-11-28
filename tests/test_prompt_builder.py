"""Phase 3: PromptBuilder includes prefs + candidate ids."""

from __future__ import annotations

from pathlib import Path

from domain.models import BudgetBand, Restaurant, UserPreferences
from integration.prompt_builder import PromptBuilder

ROOT = Path(__file__).resolve().parents[1]


def test_prompt_includes_preferences_and_candidate_ids() -> None:
    builder = PromptBuilder(ROOT / "prompts", version="v1")
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        additional_preferences="family-friendly",
        top_k=2,
    )
    candidates = [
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
            cuisines=["Italian", "Cafe"],
            rating=4.5,
            cost_for_two=450.0,
            budget_band=BudgetBand.MEDIUM,
        ),
    ]
    system, user = builder.build(prefs, candidates, top_k=2)
    assert "ONLY restaurants from the provided candidate list" in system
    assert "family-friendly" in user
    assert "Banashankari" in user
    assert "Italian" in user
    assert '"id": "42"' in user
    assert '"id": "7"' in user
    assert "Example Bistro" in user
    assert "top_k" in user.lower() or "at most 2" in user.lower()
