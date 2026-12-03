"""Join LLM ranks/explanations with authoritative dataset facts."""

from __future__ import annotations

from ai.response_parser import ParsedLlmRanking
from domain.models import RankedRecommendation, Restaurant


class RecommendationAssembler:
    """Dataset fields win over any LLM-copied name/cuisine/rating/cost."""

    def assemble(
        self,
        parsed: ParsedLlmRanking,
        candidates: list[Restaurant],
        *,
        top_k: int,
    ) -> tuple[list[RankedRecommendation], str | None]:
        by_id = {c.id: c for c in candidates}
        recommendations: list[RankedRecommendation] = []

        for index, item in enumerate(parsed.recommendations):
            if len(recommendations) >= top_k:
                break
            restaurant = by_id.get(item.id)
            if restaurant is None:
                continue
            if any(r.id == restaurant.id for r in recommendations):
                continue
            recommendations.append(
                RankedRecommendation(
                    id=restaurant.id,
                    name=restaurant.name,
                    location=restaurant.location,
                    cuisines=list(restaurant.cuisines),
                    rating=restaurant.rating,
                    cost_for_two=restaurant.cost_for_two,
                    budget_band=restaurant.budget_band,
                    rank=len(recommendations) + 1,
                    explanation=item.explanation or None,
                )
            )

        # If LLM returned fewer than top_k valid rows, pad with unused candidates
        used = {r.id for r in recommendations}
        for restaurant in candidates:
            if len(recommendations) >= top_k:
                break
            if restaurant.id in used:
                continue
            recommendations.append(
                RankedRecommendation(
                    id=restaurant.id,
                    name=restaurant.name,
                    location=restaurant.location,
                    cuisines=list(restaurant.cuisines),
                    rating=restaurant.rating,
                    cost_for_two=restaurant.cost_for_two,
                    budget_band=restaurant.budget_band,
                    rank=len(recommendations) + 1,
                    explanation=None,
                )
            )

        return recommendations, parsed.summary

    def extend(
        self,
        recommendations: list[RankedRecommendation],
        restaurants: list[Restaurant],
        *,
        top_k: int,
    ) -> list[RankedRecommendation]:
        """Append unranked restaurants (dataset order, no explanation) up to top_k."""
        result = list(recommendations)
        used = {r.id for r in result}
        for restaurant in restaurants:
            if len(result) >= top_k:
                break
            if restaurant.id in used:
                continue
            used.add(restaurant.id)
            result.append(
                RankedRecommendation(
                    id=restaurant.id,
                    name=restaurant.name,
                    location=restaurant.location,
                    cuisines=list(restaurant.cuisines),
                    rating=restaurant.rating,
                    cost_for_two=restaurant.cost_for_two,
                    budget_band=restaurant.budget_band,
                    rank=len(result) + 1,
                    explanation=None,
                )
            )
        return result

    def assemble_heuristic(
        self,
        candidates: list[Restaurant],
        *,
        top_k: int,
        explanation: str | None = None,
    ) -> list[RankedRecommendation]:
        shortlist = candidates[:top_k]
        return [
            RankedRecommendation(
                id=restaurant.id,
                name=restaurant.name,
                location=restaurant.location,
                cuisines=list(restaurant.cuisines),
                rating=restaurant.rating,
                cost_for_two=restaurant.cost_for_two,
                budget_band=restaurant.budget_band,
                rank=index,
                explanation=explanation,
            )
            for index, restaurant in enumerate(shortlist, start=1)
        ]
