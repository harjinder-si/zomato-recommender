"""Phase 2: UserPreferences validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from domain.models import BudgetBand, UserPreferences


def test_valid_preferences() -> None:
    prefs = UserPreferences(
        location="  Banashankari ",
        budget="medium",
        cuisine=" Italian",
        min_rating=4.0,
        additional_preferences="  family-friendly  ",
        top_k=3,
    )
    assert prefs.location == "Banashankari"
    assert prefs.cuisine == "Italian"
    assert prefs.budget is BudgetBand.MEDIUM
    assert prefs.additional_preferences == "family-friendly"
    assert prefs.top_k == 3


def test_rejects_blank_location() -> None:
    with pytest.raises(ValidationError):
        UserPreferences(
            location="   ",
            budget=BudgetBand.LOW,
            cuisine="Italian",
            min_rating=4.0,
        )


def test_cuisine_is_optional() -> None:
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.LOW,
        cuisine="",
        min_rating=4.0,
    )
    assert prefs.cuisine is None

    prefs_omitted = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        min_rating=4.0,
    )
    assert prefs_omitted.cuisine is None


def test_rejects_invalid_budget() -> None:
    with pytest.raises(ValidationError):
        UserPreferences(
            location="Banashankari",
            budget="cheap",  # type: ignore[arg-type]
            cuisine="Italian",
            min_rating=4.0,
        )


def test_rejects_out_of_range_min_rating() -> None:
    with pytest.raises(ValidationError):
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=6.0,
        )
    with pytest.raises(ValidationError):
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=-0.1,
        )


def test_rejects_non_positive_top_k() -> None:
    with pytest.raises(ValidationError):
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
            top_k=0,
        )


def test_blank_additional_preferences_become_none() -> None:
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        additional_preferences="   ",
    )
    assert prefs.additional_preferences is None


def test_rejects_oversized_additional_preferences() -> None:
    with pytest.raises(ValidationError):
        UserPreferences(
            location="Banashankari",
            budget=BudgetBand.MEDIUM,
            cuisine="Italian",
            min_rating=4.0,
            additional_preferences="x" * 501,
        )
