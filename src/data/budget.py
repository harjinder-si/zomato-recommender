"""Budget band mapping from cost_for_two."""

from __future__ import annotations

from domain.models import BudgetBand


def map_cost_to_budget_band(
    cost_for_two: float | None,
    *,
    low_max: float,
    medium_max: float,
) -> BudgetBand | None:
    """
    Map numeric cost to a budget band.

    Rules (inclusive upper bounds):
    - low:    cost <= low_max
    - medium: low_max < cost <= medium_max
    - high:   cost > medium_max
    - None:   cost missing
    """
    if cost_for_two is None:
        return None
    if medium_max <= low_max:
        raise ValueError("medium_max must be greater than low_max")
    if cost_for_two <= low_max:
        return BudgetBand.LOW
    if cost_for_two <= medium_max:
        return BudgetBand.MEDIUM
    return BudgetBand.HIGH
