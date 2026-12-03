"""Phase 1: hard-filter combinations and empty results."""

from __future__ import annotations

from data.repository import RestaurantRepository
from domain.models import BudgetBand, Restaurant, UserPreferences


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


def test_find_matching_all_filters() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="Italian Place"),
            _restaurant(
                id="2",
                name="Chinese Place",
                cuisines=["Chinese"],
                rating=4.5,
            ),
            _restaurant(
                id="3",
                name="Cheap Italian",
                cost_for_two=250.0,
                budget_band=BudgetBand.LOW,
                rating=4.1,
            ),
            _restaurant(
                id="4",
                name="Low Rated Italian",
                rating=3.2,
            ),
        ]
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
    )
    matches = repo.find_matching(prefs)
    assert [m.id for m in matches] == ["1"]


def _loc_prefs(location: str) -> UserPreferences:
    return UserPreferences(
        location=location, budget=BudgetBand.MEDIUM, cuisine=None, min_rating=4.0
    )


def test_location_ignores_city_and_address() -> None:
    """A Koramangala restaurant listed under city=BTM must not match a BTM search."""
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="In BTM", location="BTM", city="BTM",
                        address="1, BTM, Bangalore"),
            _restaurant(id="2", name="In Koramangala", location="Koramangala 5th Block",
                        city="BTM", address="2, Near BTM Lake, Bangalore"),
        ]
    )
    assert [m.id for m in repo.find_matching(_loc_prefs("BTM"))] == ["1"]
    assert repo.find_matching(_loc_prefs("Bangalore")) == []


def test_exact_location_does_not_include_sub_areas() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="A", location="Koramangala"),
            _restaurant(id="2", name="B", location="Koramangala 5th Block"),
        ]
    )
    assert [m.id for m in repo.find_matching(_loc_prefs("koramangala"))] == ["1"]
    assert [m.id for m in repo.find_matching(_loc_prefs("Koramangala 5th Block"))] == ["2"]


def test_free_text_location_falls_back_to_substring() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="A", location="Koramangala 5th Block"),
            _restaurant(id="2", name="B", location="Koramangala 6th Block"),
            _restaurant(id="3", name="C", location="Jayanagar"),
        ]
    )
    assert {m.id for m in repo.find_matching(_loc_prefs("Koramangala"))} == {"1", "2"}


def test_empty_results_do_not_crash() -> None:
    repo = RestaurantRepository([_restaurant()])
    prefs = UserPreferences(
        location="NowhereVille",
        budget=BudgetBand.HIGH,
        cuisine="Martian",
        min_rating=4.9,
    )
    assert repo.find_matching(prefs) == []


def test_null_rating_excluded_from_min_rating_filter() -> None:
    repo = RestaurantRepository(
        [_restaurant(id="n", rating=None, name="Unrated")]
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="Italian",
        min_rating=0.0,
    )
    assert repo.find_matching(prefs) == []


def test_cuisine_partial_overlap() -> None:
    repo = RestaurantRepository(
        [_restaurant(id="c", cuisines=["North Indian", "Chinese"])]
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine="chinese",
        min_rating=4.0,
    )
    assert len(repo.find_matching(prefs)) == 1


def test_optional_cuisine_skips_cuisine_filter() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", name="Italian Place", cuisines=["Italian"]),
            _restaurant(id="2", name="Chinese Place", cuisines=["Chinese"], rating=4.5),
        ]
    )
    prefs = UserPreferences(
        location="Banashankari",
        budget=BudgetBand.MEDIUM,
        cuisine=None,
        min_rating=4.0,
    )
    matches = repo.find_matching(prefs)
    assert {m.id for m in matches} == {"1", "2"}


def test_list_locations_sorted_unique() -> None:
    repo = RestaurantRepository(
        [
            _restaurant(id="1", location="Koramangala"),
            _restaurant(id="2", location="Banashankari"),
            _restaurant(id="3", location="Banashankari"),
            _restaurant(id="4", location="  "),
        ]
    )
    assert repo.list_locations() == ["Banashankari", "Koramangala"]
