"""Phase 2: RecommendationService shortlist behavior."""

from __future__ import annotations

from data.repository import RestaurantRepository
from domain.models import BudgetBand, Restaurant, UserPreferences
from services.recommendation_service import (
    EMPTY_MATCHES_MESSAGE,
    RecommendationService,
)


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
    default_top_k: int = 5,
    max_candidates: int = 20,
) -> RecommendationService:
    return RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=default_top_k,
        max_candidates=max_candidates,
    )


def test_returns_capped_sorted_candidates() -> None:
    service = _service(
        [
            _restaurant(id="a", name="A", rating=4.1, votes=10),
            _restaurant(id="b", name="B", rating=4.8, votes=50),
            _restaurant(id="c", name="C", rating=4.5, votes=20),
            _restaurant(id="d", name="D", rating=4.5, votes=5),
        ],
        default_top_k=2,
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
    )
    result = service.list_candidates(prefs)
    assert result.mode == "candidates"
    assert result.total_matches == 4
    assert result.returned == 2
    assert result.top_k == 2
    assert [c.id for c in result.candidates] == ["b", "c"]
    assert result.candidates[0].name == "B"
    assert result.candidates[0].cuisines == ["Italian", "Cafe"]
    assert result.candidates[0].cost_for_two == 600.0
    assert result.message is None


def test_respects_explicit_top_k_and_caps_to_max_results() -> None:
    restaurants = [
        _restaurant(id=str(i), name=f"R{i}", rating=4.0 + (i * 0.01), votes=i)
        for i in range(10)
    ]
    service = RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=5,
        max_candidates=3,
        max_results=4,
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=10,
    )
    # Without an LLM client, recommend() uses heuristic fallback (capped by max_results).
    result = service.recommend(prefs)
    assert result.mode == "fallback"
    assert result.top_k == 4
    assert result.returned == 4
    assert result.total_matches == 10
    assert len(result.recommendations) == 4


def test_max_candidates_does_not_limit_results() -> None:
    restaurants = [_restaurant(id=str(i), name=f"R{i}", votes=i) for i in range(30)]
    service = _service(restaurants, default_top_k=5, max_candidates=3)
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=25,
    )
    result = service.recommend(prefs)
    assert result.returned == 25
    assert [r.rank for r in result.recommendations] == list(range(1, 26))


def test_empty_and_overconstrained_preferences() -> None:
    service = _service([_restaurant()])
    prefs = UserPreferences(
        location="NowhereVille",
        budget=BudgetBand.HIGH,
        cuisine="Martian",
        min_rating=4.9,
    )
    result = service.list_candidates(prefs)
    assert result.candidates == []
    assert result.total_matches == 0
    assert result.returned == 0
    assert result.message == EMPTY_MATCHES_MESSAGE
