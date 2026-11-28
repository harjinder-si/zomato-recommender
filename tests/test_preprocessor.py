"""Phase 1: row preprocessing edge cases."""

from __future__ import annotations

from data.preprocessor import Preprocessor
from domain.models import BudgetBand


def test_process_row_happy_path() -> None:
    preprocessor = Preprocessor(low_max=300, medium_max=500)
    restaurant = preprocessor.process_row(
        {
            "name": "  San Churro Cafe ",
            "location": "Banashankari",
            "listed_in(city)": "Banashankari",
            "address": "1112, Banashankari, Bangalore",
            "cuisines": "Cafe, Mexican, Italian",
            "approx_cost(for two people)": "800",
            "rate": "3.8/5",
            "votes": 918,
            "rest_type": "Cafe, Casual Dining",
            "dish_liked": "Churros",
            "online_order": "Yes",
            "book_table": "No",
            "reviews_list": "Great place",
        },
        index=2,
    )
    assert restaurant is not None
    assert restaurant.id == "2"
    assert restaurant.name == "San Churro Cafe"
    assert restaurant.cuisines == ["Cafe", "Mexican", "Italian"]
    assert restaurant.cost_for_two == 800.0
    assert restaurant.budget_band == BudgetBand.HIGH
    assert restaurant.rating == 3.8
    assert restaurant.online_order is True
    assert restaurant.book_table is False


def test_missing_name_skipped() -> None:
    preprocessor = Preprocessor(low_max=300, medium_max=500)
    assert preprocessor.process_row({"name": ""}, index=0) is None
    assert preprocessor.process_row({"name": None}, index=1) is None


def test_missing_rating_and_cost() -> None:
    preprocessor = Preprocessor(low_max=300, medium_max=500)
    restaurant = preprocessor.process_row(
        {
            "name": "Mystery Spot",
            "location": "Indiranagar",
            "cuisines": "North Indian",
            "approx_cost(for two people)": "-",
            "rate": "NEW",
        },
        index=9,
    )
    assert restaurant is not None
    assert restaurant.rating is None
    assert restaurant.cost_for_two is None
    assert restaurant.budget_band is None
