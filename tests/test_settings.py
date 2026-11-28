"""Phase 0: config loads without requiring a live LLM call."""

from __future__ import annotations

from app.settings import Settings, get_settings


def test_get_settings_loads_without_api_key() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.hf_dataset_id
    assert settings.max_candidates >= 1
    assert settings.default_top_k >= 1
    assert settings.budget_medium_max > settings.budget_low_max
    assert "llm_api_key" not in settings.public_dict()
    assert "llm_api_key_set" in settings.public_dict()


def test_budget_ordering_validation() -> None:
    try:
        Settings(budget_low_max=500, budget_medium_max=400)
        raised = False
    except Exception:
        raised = True
    assert raised


def test_cors_origins_parsed() -> None:
    settings = Settings(
        cors_origins="https://app.vercel.app, http://localhost:5173,,"
    )
    assert settings.cors_origin_list == [
        "https://app.vercel.app",
        "http://localhost:5173",
    ]


def test_serve_spa_default_true() -> None:
    assert Settings().serve_spa is True
    assert Settings(serve_spa=False).serve_spa is False
