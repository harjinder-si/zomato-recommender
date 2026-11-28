"""Phase 1: budget band boundary mapping."""

from __future__ import annotations

import pytest

from data.budget import map_cost_to_budget_band
from domain.models import BudgetBand


def test_budget_boundaries() -> None:
    assert map_cost_to_budget_band(300, low_max=300, medium_max=500) == BudgetBand.LOW
    assert map_cost_to_budget_band(301, low_max=300, medium_max=500) == BudgetBand.MEDIUM
    assert map_cost_to_budget_band(500, low_max=300, medium_max=500) == BudgetBand.MEDIUM
    assert map_cost_to_budget_band(501, low_max=300, medium_max=500) == BudgetBand.HIGH


def test_missing_cost_maps_to_none() -> None:
    assert map_cost_to_budget_band(None, low_max=300, medium_max=500) is None


def test_invalid_thresholds_raise() -> None:
    with pytest.raises(ValueError):
        map_cost_to_budget_band(100, low_max=500, medium_max=400)
