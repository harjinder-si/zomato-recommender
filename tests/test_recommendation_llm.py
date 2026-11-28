"""Phase 3: recommend() AI path, retry, and LLM failure fallback."""

from __future__ import annotations

import json
from pathlib import Path

from ai.llm_client import LlmError, StaticLlmClient
from data.repository import RestaurantRepository
from domain.models import BudgetBand, Restaurant, UserPreferences
from integration.prompt_builder import PromptBuilder
from services.recommendation_service import RecommendationService

ROOT = Path(__file__).resolve().parents[1]


def _restaurant(**overrides) -> Restaurant:
    base = {
        "id": "1",
        "name": "Example Bistro",
        "location": "Banashankari",
        "city": "Banashankari",
        "address": "Banashankari, Bangalore",
        "cuisines": ["Italian", "Cafe"],
        "cost_for_two": 600.0,
        "budget_band": BudgetBand.MEDIUM,
        "rating": 4.2,
        "votes": 100,
    }
    base.update(overrides)
    return Restaurant(**base)


def _service(
    restaurants: list[Restaurant],
    *,
    llm_client: StaticLlmClient | None = None,
    llm_enabled: bool = True,
    max_candidates: int = 20,
    default_top_k: int = 2,
) -> RecommendationService:
    return RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=default_top_k,
        max_candidates=max_candidates,
        llm_enabled=llm_enabled,
        llm_client=llm_client,
        prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
    )


def test_ai_ranking_uses_llm_order_and_explanations() -> None:
    client = StaticLlmClient(
        [
            json.dumps(
                {
                    "summary": "Italian shortlist",
                    "recommendations": [
                        {
                            "id": "low",
                            "name": "Quiet Place",
                            "rank": 1,
                            "explanation": "Best soft-pref match.",
                        },
                        {
                            "id": "high",
                            "name": "Top Rated",
                            "rank": 2,
                            "explanation": "Strong rating backup.",
                        },
                    ],
                }
            )
        ]
    )
    service = _service(
        [
            _restaurant(id="high", name="Top Rated", rating=4.9, votes=200),
            _restaurant(id="low", name="Quiet Place", rating=4.1, votes=20),
        ],
        llm_client=client,
    )
    result = service.recommend(
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
            additional_preferences="quiet ambience",
            top_k=2,
        )
    )
    assert result.mode == "ai"
    assert [r.id for r in result.recommendations] == ["low", "high"]
    assert result.recommendations[0].explanation == "Best soft-pref match."
    assert result.summary == "Italian shortlist"
    assert result.recommendations[0].name == "Quiet Place"
    assert result.recommendations[0].rating == 4.1


def test_fallback_when_llm_throws() -> None:
    client = StaticLlmClient(error=LlmError("boom"))
    service = _service(
        [
            _restaurant(id="a", name="A", rating=4.1),
            _restaurant(id="b", name="B", rating=4.8),
        ],
        llm_client=client,
    )
    result = service.recommend(
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
            top_k=2,
        )
    )
    assert result.mode == "fallback"
    assert [r.id for r in result.recommendations] == ["b", "a"]
    assert result.message
    assert "AI ranking unavailable" in result.message


def test_retry_on_malformed_then_success() -> None:
    client = StaticLlmClient(
        [
            "not-json",
            json.dumps(
                {
                    "summary": "Recovered",
                    "recommendations": [
                        {
                            "id": "1",
                            "name": "Example Bistro",
                            "rank": 1,
                            "explanation": "Fits prefs.",
                        }
                    ],
                }
            ),
        ]
    )
    service = _service([_restaurant()], llm_client=client, default_top_k=1)
    result = service.recommend(
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
        )
    )
    assert result.mode == "ai"
    assert len(client.calls) == 2
    assert "previous reply was not valid json" in client.calls[1]["user"].lower()


def test_max_candidates_enforced_before_prompt() -> None:
    restaurants = [
        _restaurant(id=str(i), name=f"R{i}", rating=4.0 + i * 0.01, votes=i)
        for i in range(10)
    ]
    client = StaticLlmClient(
        [
            json.dumps(
                {
                    "summary": "capped",
                    "recommendations": [
                        {
                            "id": "9",
                            "name": "R9",
                            "rank": 1,
                            "explanation": "top",
                        }
                    ],
                }
            )
        ]
    )
    service = _service(
        restaurants,
        llm_client=client,
        max_candidates=3,
        default_top_k=1,
    )
    result = service.recommend(
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
        )
    )
    assert result.mode == "ai"
    # Prompt should only include the top 3 by repository sort (highest rating first)
    user_prompt = client.calls[0]["user"]
    assert '"id": "9"' in user_prompt
    assert '"id": "8"' in user_prompt
    assert '"id": "7"' in user_prompt
    assert '"id": "0"' not in user_prompt
