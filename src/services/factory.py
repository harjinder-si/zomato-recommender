"""Build application services from settings + data / AI layers."""

from __future__ import annotations

from app.settings import Settings, get_settings
from ai.assembler import RecommendationAssembler
from ai.llm_client import GroqLlmClient, LlmClient
from ai.response_parser import ResponseParser
from data.factory import build_repository
from data.repository import RestaurantRepository
from domain.models import Restaurant
from integration.prompt_builder import PromptBuilder
from services.recommendation_service import RecommendationService


def build_prompt_builder(settings: Settings | None = None) -> PromptBuilder:
    cfg = settings or get_settings()
    return PromptBuilder(cfg.prompt_templates_path, version=cfg.prompt_version)


def build_llm_client(settings: Settings | None = None) -> LlmClient | None:
    cfg = settings or get_settings()
    if not cfg.llm_enabled:
        return None
    api_key = cfg.resolved_llm_api_key
    if not api_key:
        return None
    provider = (cfg.llm_provider or "groq").strip().lower()
    if provider != "groq":
        raise ValueError(
            f"Unsupported LLM_PROVIDER={cfg.llm_provider!r}; only 'groq' is configured."
        )
    return GroqLlmClient(
        api_key=api_key,
        model=cfg.llm_model,
        temperature=cfg.llm_temperature,
        max_tokens=cfg.llm_max_tokens,
        timeout_seconds=float(cfg.llm_timeout_seconds),
    )


def build_recommendation_service(
    settings: Settings | None = None,
    *,
    repository: RestaurantRepository | None = None,
    restaurants: list[Restaurant] | None = None,
    force_refresh: bool = False,
    llm_client: LlmClient | None = None,
) -> RecommendationService:
    cfg = settings or get_settings()
    repo = repository or build_repository(
        cfg, force_refresh=force_refresh, restaurants=restaurants
    )

    client = llm_client
    prompt_builder: PromptBuilder | None = None
    if cfg.llm_enabled:
        prompt_builder = build_prompt_builder(cfg)
        if client is None:
            client = build_llm_client(cfg)

    return RecommendationService(
        repo,
        default_top_k=cfg.default_top_k,
        max_candidates=cfg.max_candidates,
        max_results=cfg.max_results,
        llm_enabled=cfg.llm_enabled and client is not None,
        llm_client=client,
        prompt_builder=prompt_builder,
        response_parser=ResponseParser(),
        assembler=RecommendationAssembler(),
    )
