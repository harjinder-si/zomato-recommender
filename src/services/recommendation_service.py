"""Recommendation orchestration: filter → (optional) Groq rank/explain → assemble."""

from __future__ import annotations

from ai.assembler import RecommendationAssembler
from ai.llm_client import LlmClient, LlmError
from ai.response_parser import ParseError, ResponseParser
from data.repository import RestaurantRepository
from domain.models import (
    CandidateListResult,
    CandidateRestaurant,
    RecommendationResult,
    Restaurant,
    UserPreferences,
)
from integration.prompt_builder import PromptBuilder

EMPTY_MATCHES_MESSAGE = (
    "No restaurants matched your filters. Try relaxing location, cuisine, "
    "budget band, or minimum rating."
)

FALLBACK_MESSAGE = (
    "AI ranking unavailable — showing rating-sorted matches from the dataset."
)

FALLBACK_EXPLANATION = "Sorted by rating (fallback; AI ranking unavailable)."


def restaurant_to_candidate(restaurant: Restaurant) -> CandidateRestaurant:
    return CandidateRestaurant(
        id=restaurant.id,
        name=restaurant.name,
        location=restaurant.location,
        cuisines=list(restaurant.cuisines),
        rating=restaurant.rating,
        cost_for_two=restaurant.cost_for_two,
        budget_band=restaurant.budget_band,
    )


class RecommendationService:
    """Hard-filter candidates; optionally rank/explain with Groq LLM."""

    def __init__(
        self,
        repository: RestaurantRepository,
        *,
        default_top_k: int = 5,
        max_candidates: int = 20,
        max_results: int = 100,
        llm_enabled: bool = False,
        llm_client: LlmClient | None = None,
        prompt_builder: PromptBuilder | None = None,
        response_parser: ResponseParser | None = None,
        assembler: RecommendationAssembler | None = None,
    ) -> None:
        if default_top_k < 1:
            raise ValueError("default_top_k must be >= 1")
        if max_candidates < 1:
            raise ValueError("max_candidates must be >= 1")
        if max_results < 1:
            raise ValueError("max_results must be >= 1")
        self._repository = repository
        self._default_top_k = default_top_k
        self._max_candidates = max_candidates
        self._max_results = max_results
        self._llm_enabled = llm_enabled
        self._llm_client = llm_client
        self._prompt_builder = prompt_builder
        self._parser = response_parser or ResponseParser()
        self._assembler = assembler or RecommendationAssembler()

    def resolve_top_k(self, preferences: UserPreferences) -> int:
        requested = (
            preferences.top_k if preferences.top_k is not None else self._default_top_k
        )
        return max(1, min(requested, self._max_results))

    def list_locations(self) -> list[str]:
        return self._repository.list_locations()

    def list_candidates(self, preferences: UserPreferences) -> CandidateListResult:
        """Return dataset-fact candidates only (Phase 2 path; LLM not used)."""
        top_k = self.resolve_top_k(preferences)
        matches = self._repository.find_matching(preferences)

        if not matches:
            return CandidateListResult(
                preferences=preferences,
                total_matches=0,
                returned=0,
                top_k=top_k,
                candidates=[],
                message=EMPTY_MATCHES_MESSAGE,
            )

        shortlist = matches[:top_k]
        return CandidateListResult(
            preferences=preferences,
            total_matches=len(matches),
            returned=len(shortlist),
            top_k=top_k,
            candidates=[restaurant_to_candidate(r) for r in shortlist],
            message=None,
        )

    def recommend(self, preferences: UserPreferences) -> RecommendationResult:
        """Filter → cap → Groq rank/explain (or heuristic fallback)."""
        top_k = self.resolve_top_k(preferences)
        matches = self._repository.find_matching(preferences)

        if not matches:
            return RecommendationResult(
                mode="empty",
                preferences=preferences,
                total_matches=0,
                returned=0,
                top_k=top_k,
                recommendations=[],
                summary=None,
                message=EMPTY_MATCHES_MESSAGE,
            )

        llm_pool = matches[: self._max_candidates]

        if not self._can_use_llm():
            return self._fallback_result(
                preferences=preferences,
                matches=matches,
                llm_pool=llm_pool,
                top_k=top_k,
                message=FALLBACK_MESSAGE if self._llm_enabled else None,
            )

        assert self._llm_client is not None
        assert self._prompt_builder is not None

        # The LLM only ranks the best `max_candidates`; anything beyond that
        # (when more results are requested) follows in dataset order.
        llm_top_k = min(top_k, len(llm_pool))
        system, user = self._prompt_builder.build(
            preferences, llm_pool, top_k=llm_top_k
        )
        try:
            raw = self._llm_client.generate(system=system, user=user)
            parsed = self._try_parse_with_retry(
                raw, llm_pool, system=system, user=user
            )
            recommendations, summary = self._assembler.assemble(
                parsed, llm_pool, top_k=llm_top_k
            )
            recommendations = self._assembler.extend(
                recommendations, matches, top_k=top_k
            )
            if not recommendations:
                return self._fallback_result(
                    preferences=preferences,
                    matches=matches,
                    llm_pool=llm_pool,
                    top_k=top_k,
                    message=FALLBACK_MESSAGE,
                )
            return RecommendationResult(
                mode="ai",
                preferences=preferences,
                total_matches=len(matches),
                returned=len(recommendations),
                top_k=top_k,
                recommendations=recommendations,
                summary=summary,
                message=None,
            )
        except (LlmError, ParseError):
            return self._fallback_result(
                preferences=preferences,
                matches=matches,
                llm_pool=llm_pool,
                top_k=top_k,
                message=FALLBACK_MESSAGE,
            )

    def _can_use_llm(self) -> bool:
        return bool(
            self._llm_enabled and self._llm_client is not None and self._prompt_builder
        )

    def _try_parse_with_retry(
        self,
        raw: str,
        candidates: list[Restaurant],
        *,
        system: str,
        user: str,
    ):
        assert self._llm_client is not None
        assert self._prompt_builder is not None
        try:
            return self._parser.parse(raw, candidates)
        except ParseError:
            retry_user = f"{user}\n\n{self._prompt_builder.retry_suffix}"
            retry_raw = self._llm_client.generate(system=system, user=retry_user)
            return self._parser.parse(retry_raw, candidates)

    def _fallback_result(
        self,
        *,
        preferences: UserPreferences,
        matches: list[Restaurant],
        llm_pool: list[Restaurant],
        top_k: int,
        message: str | None,
    ) -> RecommendationResult:
        recommendations = self._assembler.assemble_heuristic(
            matches,
            top_k=top_k,
            explanation=FALLBACK_EXPLANATION if message else None,
        )
        return RecommendationResult(
            mode="fallback",
            preferences=preferences,
            total_matches=len(matches),
            returned=len(recommendations),
            top_k=top_k,
            recommendations=recommendations,
            summary=None,
            message=message,
        )
