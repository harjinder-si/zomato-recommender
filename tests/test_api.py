"""Phase 2/3: FastAPI preference schema + candidate/recommend endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from ai.llm_client import StaticLlmClient
from app.api import create_app
from app.settings import Settings
from data.repository import RestaurantRepository
from domain.models import BudgetBand, Restaurant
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


def _make_app(*, llm: bool = False, settings: Settings | None = None) -> object:
    restaurants = [
        _restaurant(id="1", name="Italian Place", rating=4.4),
        _restaurant(
            id="2",
            name="Chinese Place",
            cuisines=["Chinese"],
            rating=4.6,
        ),
    ]
    llm_client = None
    prompt_builder = None
    if llm:
        prompt_builder = PromptBuilder(ROOT / "prompts", version="v1")
        llm_client = StaticLlmClient(
            [
                json.dumps(
                    {
                        "summary": "Italian match",
                        "recommendations": [
                            {
                                "id": "1",
                                "name": "Italian Place",
                                "rank": 1,
                                "explanation": "Matches Italian + rating prefs.",
                            }
                        ],
                    }
                )
            ]
        )
    service = RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=5,
        max_candidates=20,
        llm_enabled=llm,
        llm_client=llm_client,
        prompt_builder=prompt_builder,
    )
    return create_app(settings=settings, service=service, load_catalog=False)


def test_health_and_ui_shell() -> None:
    with TestClient(_make_app()) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["phase"] == 4

        page = client.get("/")
        assert page.status_code == 200
        # Vite build (web/dist) or explicit build hint when dist is missing.
        if "Frontend not built" in page.text:
            assert "npm run build" in page.text
            return

        assert "Zomato Recommender" in page.text
        assert 'id="root"' in page.text
        assert "/assets/" in page.text
        assert "Budget for two" not in page.text


def test_serve_spa_disabled_returns_api_root() -> None:
    with TestClient(_make_app(settings=Settings(serve_spa=False))) as client:
        page = client.get("/")
        assert page.status_code == 200
        body = page.json()
        assert "SPA served separately" in body["message"]
        assert body["health"] == "/health"


def test_cors_allows_configured_origin() -> None:
    settings = Settings(cors_origins="https://app.vercel.app")
    with TestClient(_make_app(settings=settings)) as client:
        response = client.options(
            "/api/meta",
            headers={
                "Origin": "https://app.vercel.app",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        assert (
            response.headers.get("access-control-allow-origin")
            == "https://app.vercel.app"
        )


def test_meta_locations() -> None:
    with TestClient(_make_app()) as client:
        response = client.get("/api/meta")
        assert response.status_code == 200
        assert response.json()["locations"] == ["Banashankari"]


def test_candidates_endpoint_happy_path() -> None:
    with TestClient(_make_app()) as client:
        response = client.post(
            "/api/candidates",
            json={
                "location": "Banashankari",
                "budget": "medium",
                "cuisine": "Italian",
                "min_rating": 4.0,
                "top_k": 3,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "candidates"
        assert body["total_matches"] == 1
        assert body["candidates"][0]["name"] == "Italian Place"


def test_recommend_ai_path() -> None:
    with TestClient(_make_app(llm=True)) as client:
        response = client.post(
            "/api/recommend",
            json={
                "location": "Banashankari",
                "budget": "medium",
                "cuisine": "Italian",
                "min_rating": 4.0,
                "additional_preferences": "family-friendly",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "ai"
        assert body["recommendations"][0]["explanation"]
        assert body["summary"] == "Italian match"


def test_recommend_empty_state() -> None:
    with TestClient(_make_app()) as client:
        response = client.post(
            "/api/recommend",
            json={
                "location": "Nowhere",
                "budget": "high",
                "cuisine": "Martian",
                "min_rating": 4.9,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "empty"
        assert body["recommendations"] == []
        assert "relax" in (body["message"] or "").lower()


def test_recommend_without_cuisine() -> None:
    with TestClient(_make_app()) as client:
        response = client.post(
            "/api/recommend",
            json={
                "location": "Banashankari",
                "budget": "medium",
                "min_rating": 4.0,
                "top_k": 5,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] in {"ai", "fallback"}
        assert body["total_matches"] == 2
        assert body["returned"] == 2


def test_invalid_preferences_rejected() -> None:
    with TestClient(_make_app()) as client:
        response = client.post(
            "/api/candidates",
            json={
                "location": " ",
                "budget": "medium",
                "cuisine": "Italian",
                "min_rating": 4.0,
            },
        )
        assert response.status_code == 422

        response = client.post(
            "/api/candidates",
            json={
                "location": "Banashankari",
                "budget": "cheap",
                "cuisine": "Italian",
                "min_rating": 4.0,
            },
        )
        assert response.status_code == 422
