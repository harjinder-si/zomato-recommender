"""Unit tests: duplicate listings, assembler de-dupe, Groq error handling, token budget."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from ai.assembler import RecommendationAssembler
from ai.llm_client import GroqLlmClient, LlmError, StaticLlmClient
from ai.response_parser import ParsedLlmRanking, ParsedRecommendation
from app.settings import Settings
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
        "address": "1st Main, Banashankari, Bangalore",
        "cuisines": ["Italian", "Cafe"],
        "cost_for_two": 600.0,
        "budget_band": BudgetBand.MEDIUM,
        "rating": 4.2,
        "votes": 100,
    }
    base.update(overrides)
    return Restaurant(**base)


def _prefs(**overrides) -> UserPreferences:
    base = {
        "location": "Banashankari",
        "budget": BudgetBand.MEDIUM,
        "cuisine": None,
        "min_rating": 4.0,
    }
    base.update(overrides)
    return UserPreferences(**base)


# --- Repository de-duplication -------------------------------------------------


def test_duplicate_listings_collapse_to_one() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1"),
            _restaurant(id="2"),
            _restaurant(id="3"),
        ]
    )
    matches = repo.find_matching(_prefs())
    assert len(matches) == 1


def test_dedupe_keeps_best_ranked_copy() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="low", rating=4.1, votes=10),
            _restaurant(id="best", rating=4.6, votes=500),
        ]
    )
    matches = repo.find_matching(_prefs())
    assert [m.id for m in matches] == ["best"]


def test_dedupe_is_case_and_whitespace_insensitive() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="Example Bistro"),
            _restaurant(id="2", name="  EXAMPLE bistro "),
        ]
    )
    assert len(repo.find_matching(_prefs())) == 1


def test_same_name_different_address_are_kept() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", address="1st Main, Banashankari"),
            _restaurant(id="2", address="9th Cross, Banashankari"),
        ]
    )
    assert {m.id for m in repo.find_matching(_prefs())} == {"1", "2"}


def test_different_names_same_address_are_kept() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="Place A"),
            _restaurant(id="2", name="Place B"),
        ]
    )
    assert len(repo.find_matching(_prefs())) == 2


def test_dedupe_handles_missing_address() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", address=None),
            _restaurant(id="2", address=None),
        ]
    )
    assert len(repo.find_matching(_prefs())) == 1


def test_dedupe_does_not_mutate_catalog() -> None:
    repo = RestaurantRepository([_restaurant(id="1"), _restaurant(id="2")])
    repo.find_matching(_prefs())
    assert len(repo) == 2


# --- Assembler -------------------------------------------------------------------


def test_assembler_skips_repeated_ids_from_llm() -> None:
    candidates = [
        _restaurant(id="1", name="A", address="a"),
        _restaurant(id="2", name="B", address="b"),
        _restaurant(id="3", name="C", address="c"),
    ]
    parsed = ParsedLlmRanking(
        recommendations=[
            ParsedRecommendation(id="1", rank=1, explanation="first"),
            ParsedRecommendation(id="1", rank=2, explanation="dup"),
            ParsedRecommendation(id="2", rank=3, explanation="second"),
        ]
    )
    rows, _ = RecommendationAssembler().assemble(parsed, candidates, top_k=3)
    ids = [r.id for r in rows]
    assert ids == ["1", "2", "3"]  # "3" is padded from unused candidates
    assert [r.rank for r in rows] == [1, 2, 3]
    assert rows[0].explanation == "first"


def test_assembler_padding_never_repeats() -> None:
    candidates = [_restaurant(id="1"), _restaurant(id="2", name="B", address="b")]
    parsed = ParsedLlmRanking(
        recommendations=[ParsedRecommendation(id="1", rank=1)]
    )
    rows, _ = RecommendationAssembler().assemble(parsed, candidates, top_k=5)
    assert [r.id for r in rows] == ["1", "2"]


# --- Service: end-to-end uniqueness ------------------------------------------------


def _service(restaurants, *, llm_payload: dict | None = None) -> RecommendationService:
    if llm_payload is None:
        return RecommendationService(RestaurantRepository(restaurants), default_top_k=5)
    return RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=5,
        llm_enabled=True,
        llm_client=StaticLlmClient([json.dumps(llm_payload)]),
        prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
    )


def test_service_fallback_has_no_duplicates() -> None:
    restaurants = [_restaurant(id=str(i)) for i in range(5)]
    result = _service(restaurants).recommend(_prefs())
    assert result.returned == 1
    assert result.total_matches == 1


def test_service_ai_path_has_no_duplicates() -> None:
    restaurants = [
        _restaurant(id="1"),
        _restaurant(id="2"),  # duplicate listing of id 1
        _restaurant(id="3", name="Other", address="elsewhere", rating=4.0),
    ]
    payload = {
        "summary": "ok",
        "recommendations": [
            {"id": "1", "rank": 1, "explanation": "a"},
            {"id": "1", "rank": 2, "explanation": "again"},
            {"id": "3", "rank": 3, "explanation": "b"},
        ],
    }
    result = _service(restaurants, llm_payload=payload).recommend(_prefs())
    assert result.mode == "ai"
    keys = [(r.name, r.location) for r in result.recommendations]
    assert len(keys) == len(set(keys)) == 2


# --- Groq client error handling ----------------------------------------------------


class _FakeCompletions:
    def __init__(self, *, error: Exception | None = None, content: str | None = "{}"):
        self._error = error
        self._content = content
        self.kwargs: dict = {}

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self._error:
            raise self._error
        message = SimpleNamespace(content=self._content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def _groq_client(fake: _FakeCompletions, **kwargs) -> GroqLlmClient:
    client = GroqLlmClient(api_key="test-key", model="m", **kwargs)
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=fake))
    return client


def test_groq_400_becomes_llm_error() -> None:
    fake = _FakeCompletions(
        error=RuntimeError("Error code: 400 - json_validate_failed")
    )
    with pytest.raises(LlmError, match="json_validate_failed"):
        _groq_client(fake).generate(system="s", user="u")


def test_groq_empty_content_raises() -> None:
    with pytest.raises(LlmError):
        _groq_client(_FakeCompletions(content="  ")).generate(system="s", user="u")


def test_groq_passes_configured_max_tokens() -> None:
    fake = _FakeCompletions(content='{"ok": true}')
    out = _groq_client(fake, max_tokens=4096).generate(system="s", user="u")
    assert out == '{"ok": true}'
    assert fake.kwargs["max_tokens"] == 4096
    assert fake.kwargs["response_format"] == {"type": "json_object"}


def test_service_falls_back_when_groq_returns_400() -> None:
    service = RecommendationService(
        RestaurantRepository([_restaurant(id="1")]),
        default_top_k=5,
        llm_enabled=True,
        llm_client=StaticLlmClient(error=LlmError("Groq request failed: 400")),
        prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
    )
    result = service.recommend(_prefs())
    assert result.mode == "fallback"
    assert result.returned == 1
    assert result.message


# --- Settings ------------------------------------------------------------------------


def test_default_max_tokens_leaves_room_for_reasoning(monkeypatch) -> None:
    monkeypatch.delenv("LLM_MAX_TOKENS", raising=False)
    settings = Settings(_env_file=None)
    assert settings.llm_max_tokens >= 4096


# --- Location + large result sets (added with max_results / pagination) ---------------


def test_ai_path_ranks_pool_then_appends_rest_up_to_top_k() -> None:
    restaurants = [
        _restaurant(id=str(i), name=f"R{i}", address=f"a{i}", votes=100 - i)
        for i in range(12)
    ]
    payload = {
        "summary": "s",
        "recommendations": [
            {"id": "2", "rank": 1, "explanation": "best"},
            {"id": "0", "rank": 2, "explanation": "next"},
        ],
    }
    service = RecommendationService(
        RestaurantRepository(restaurants),
        default_top_k=5,
        max_candidates=4,  # LLM only sees the 4 best
        max_results=100,
        llm_enabled=True,
        llm_client=StaticLlmClient([json.dumps(payload)]),
        prompt_builder=PromptBuilder(ROOT / "prompts", version="v1"),
    )
    result = service.recommend(_prefs(top_k=10))
    assert result.mode == "ai"
    assert result.returned == 10
    ids = [r.id for r in result.recommendations]
    assert len(set(ids)) == 10
    assert ids[:2] == ["2", "0"]  # LLM order first
    assert [r.rank for r in result.recommendations] == list(range(1, 11))
    assert result.recommendations[0].explanation == "best"
    assert result.recommendations[-1].explanation is None  # beyond LLM pool


def test_top_k_above_100_rejected_by_schema() -> None:
    with pytest.raises(Exception):
        _prefs(top_k=101)
    assert _prefs(top_k=100).top_k == 100
