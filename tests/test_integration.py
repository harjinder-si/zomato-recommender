"""Integration tests: API ↔ service ↔ repository, real cached catalog, optional live Groq.

Live Groq test is opt-in:  set RUN_LIVE_LLM=1 (PowerShell: $env:RUN_LIVE_LLM="1")
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai.llm_client import StaticLlmClient
from app.api import create_app
from app.settings import Settings, get_settings
from data.factory import build_repository
from data.repository import RestaurantRepository
from domain.models import BudgetBand, Restaurant, UserPreferences
from integration.prompt_builder import PromptBuilder
from services.factory import build_recommendation_service
from services.recommendation_service import RecommendationService

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "cache" / "restaurants.jsonl"


def _restaurant(**overrides) -> Restaurant:
    base = {
        "id": "1",
        "name": "Example Bistro",
        "location": "Banashankari",
        "city": "Banashankari",
        "address": "1st Main, Banashankari",
        "cuisines": ["Italian"],
        "cost_for_two": 600.0,
        "budget_band": BudgetBand.MEDIUM,
        "rating": 4.2,
        "votes": 100,
    }
    base.update(overrides)
    return Restaurant(**base)


def _unique_keys(items) -> bool:
    """True when no listing repeats (same name + location + address).

    Branches of a chain at different addresses are legitimately separate.
    """
    keys = [
        (i.name.casefold(), i.location.casefold(), (getattr(i, "address", None) or "").casefold())
        for i in items
    ]
    return len(keys) == len(set(keys))


# --- API with duplicate dataset rows ----------------------------------------------


def _client(*, llm_responses: list[str] | None = None) -> TestClient:
    restaurants = [
        _restaurant(id="1", name="Dup Place", rating=4.5),
        _restaurant(id="2", name="Dup Place", rating=4.5),
        _restaurant(id="3", name="Dup Place", rating=4.5),
        _restaurant(id="4", name="Other Place", address="elsewhere", rating=4.1),
    ]
    kwargs = {}
    if llm_responses is not None:
        kwargs = dict(
            llm_enabled=True,
            llm_client=StaticLlmClient(llm_responses),
            prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
        )
    service = RecommendationService(
        RestaurantRepository(restaurants), default_top_k=5, **kwargs
    )
    app = create_app(
        settings=Settings(serve_spa=False), service=service, load_catalog=False
    )
    return TestClient(app)


_PAYLOAD = {"location": "Banashankari", "budget": "medium", "min_rating": 4.0}


def test_api_fallback_returns_unique_restaurants() -> None:
    with _client() as client:
        body = client.post("/api/recommend", json=_PAYLOAD).json()
    names = [r["name"] for r in body["recommendations"]]
    assert sorted(names) == ["Dup Place", "Other Place"]
    assert body["total_matches"] == 2
    assert [r["rank"] for r in body["recommendations"]] == [1, 2]


def test_api_ai_path_with_repeated_llm_ids_returns_unique() -> None:
    llm = json.dumps(
        {
            "summary": "s",
            "recommendations": [
                {"id": "1", "rank": 1, "explanation": "a"},
                {"id": "2", "rank": 2, "explanation": "dup of 1"},
                {"id": "3", "rank": 3, "explanation": "dup of 1"},
            ],
        }
    )
    with _client(llm_responses=[llm]) as client:
        body = client.post("/api/recommend", json=_PAYLOAD).json()
    # ids 2/3 are filtered out as duplicates before reaching the LLM pool,
    # so the parser drops them as unknown and the assembler pads with the rest.
    assert body["mode"] in {"ai", "fallback"}
    names = [r["name"] for r in body["recommendations"]]
    assert len(names) == len(set(names))


def test_api_survives_groq_400_with_fallback() -> None:
    from ai.llm_client import LlmError

    restaurants = [_restaurant(id="1")]
    service = RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=5,
        llm_enabled=True,
        llm_client=StaticLlmClient(
            error=LlmError("Error code: 400 - json_validate_failed")
        ),
        prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
    )
    app = create_app(
        settings=Settings(serve_spa=False), service=service, load_catalog=False
    )
    with TestClient(app) as client:
        response = client.post("/api/recommend", json=_PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "fallback"
    assert body["returned"] == 1


# --- Real cached catalog ----------------------------------------------------------

needs_catalog = pytest.mark.skipif(
    not CATALOG.exists(), reason="data/cache/restaurants.jsonl not present"
)


@pytest.fixture(scope="module")
def real_repo() -> RestaurantRepository:
    return build_repository(Settings(llm_enabled=False, _env_file=None))


@needs_catalog
def test_real_catalog_loads(real_repo: RestaurantRepository) -> None:
    assert len(real_repo) > 1000
    assert real_repo.list_locations()


@needs_catalog
def test_real_catalog_has_raw_duplicates_but_results_are_unique(
    real_repo: RestaurantRepository,
) -> None:
    """The raw dataset repeats restaurants; query results must not."""
    for location in ("Banashankari", "Koramangala 5th Block", "Indiranagar"):
        for budget in BudgetBand:
            prefs = UserPreferences(
                location=location, budget=budget, cuisine=None, min_rating=3.5
            )
            matches = real_repo.find_matching(prefs)
            assert _unique_keys(matches), f"duplicates for {location}/{budget}"

    # Sanity: the raw catalog really does contain repeated listings.
    seen: set[tuple[str, str, str]] = set()
    raw_duplicates = 0
    for r in real_repo.all():
        key = (r.name.casefold(), r.location.casefold(), (r.address or "").casefold())
        if key in seen:
            raw_duplicates += 1
        seen.add(key)
    assert raw_duplicates > 0, "expected the raw catalog to contain duplicate rows"


@needs_catalog
def test_real_catalog_service_fallback_unique(
    real_repo: RestaurantRepository,
) -> None:
    service = RecommendationService(real_repo, default_top_k=10, max_candidates=20)
    for location in ("Banashankari", "Koramangala 5th Block", "Indiranagar"):
        result = service.recommend(
            UserPreferences(
                location=location,
                budget=BudgetBand.MEDIUM,
                cuisine=None,
                min_rating=3.5,
                top_k=10,
            )
        )
        assert len({r.id for r in result.recommendations}) == result.returned
        assert _unique_keys(
            [real_repo.get_by_id(r.id) for r in result.recommendations]
        )
        assert [r.rank for r in result.recommendations] == list(
            range(1, result.returned + 1)
        )


# --- Live Groq (opt-in) -----------------------------------------------------------

live = pytest.mark.skipif(
    os.environ.get("RUN_LIVE_LLM") != "1", reason="set RUN_LIVE_LLM=1 to call Groq"
)


@live
@needs_catalog
def test_live_groq_recommend_returns_ai_unique_results() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    if not (settings.llm_enabled and settings.resolved_llm_api_key):
        pytest.skip("LLM not configured in .env")
    service = build_recommendation_service(settings)
    result = service.recommend(
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine=None,
            min_rating=4.0,
            top_k=5,
        )
    )
    assert result.mode == "ai", result.message
    assert result.returned == 5
    assert len({r.id for r in result.recommendations}) == 5
    assert all(r.explanation for r in result.recommendations)


@needs_catalog
def test_real_catalog_btm_results_are_all_in_btm(
    real_repo: RestaurantRepository,
) -> None:
    """Regression: BTM search returned Koramangala/Jayanagar places and eat.fit x9."""
    matches = real_repo.find_matching(
        UserPreferences(
            location="BTM", budget=BudgetBand.MEDIUM, cuisine=None, min_rating=4.0
        )
    )
    assert matches
    assert {m.location for m in matches} == {"BTM"}
    assert sum(1 for m in matches if m.name.lower() == "eat.fit") == 1


@needs_catalog
def test_real_catalog_returns_up_to_100_unique_results(
    real_repo: RestaurantRepository,
) -> None:
    service = RecommendationService(real_repo, default_top_k=10)
    result = service.recommend(
        UserPreferences(
            location="BTM",
            budget=BudgetBand.MEDIUM,
            cuisine=None,
            min_rating=3.5,
            top_k=100,
        )
    )
    assert result.returned == min(100, result.total_matches)
    assert result.returned > 20  # more than the LLM pool size
    assert len({r.id for r in result.recommendations}) == result.returned
