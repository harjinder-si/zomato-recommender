"""In-memory restaurant catalog with hard-preference filters."""

from __future__ import annotations

from data.normalize import normalize_key
from domain.models import BudgetBand, Restaurant, UserPreferences


class RestaurantRepository:
    def __init__(self, restaurants: list[Restaurant]) -> None:
        self._restaurants = list(restaurants)
        self._location_keys = {
            normalize_key(r.location) for r in self._restaurants if r.location
        }

    def __len__(self) -> int:
        return len(self._restaurants)

    def all(self) -> list[Restaurant]:
        return list(self._restaurants)

    def get_by_id(self, restaurant_id: str) -> Restaurant | None:
        for restaurant in self._restaurants:
            if restaurant.id == restaurant_id:
                return restaurant
        return None

    def list_locations(self) -> list[str]:
        """Distinct restaurant locations for UI dropdowns."""
        values = {
            restaurant.location.strip()
            for restaurant in self._restaurants
            if restaurant.location and restaurant.location.strip()
        }
        return sorted(values, key=str.casefold)

    def find_matching(self, preferences: UserPreferences) -> list[Restaurant]:
        """Apply hard filters: location, optional cuisine, min rating, budget band."""
        location_key = normalize_key(preferences.location)
        # An exact area name (e.g. the dropdown value "BTM") matches only that area.
        # Free text that is not a known area falls back to a substring match.
        exact_location = location_key in self._location_keys
        cuisine_key = normalize_key(preferences.cuisine) if preferences.cuisine else ""
        matches: list[Restaurant] = []

        for restaurant in self._restaurants:
            if not self._matches_location(restaurant, location_key, exact_location):
                continue
            if cuisine_key and not self._matches_cuisine(restaurant, cuisine_key):
                continue
            if not self._matches_rating(restaurant, preferences.min_rating):
                continue
            if not self._matches_budget(restaurant, preferences.budget):
                continue
            matches.append(restaurant)

        # Deterministic ordering: rating desc, votes desc, name, id
        matches.sort(
            key=lambda r: (
                -(r.rating if r.rating is not None else float("-inf")),
                -(r.votes if r.votes is not None else -1),
                r.name.casefold(),
                r.id,
            )
        )
        return self._dedupe(matches)

    @staticmethod
    def _dedupe(restaurants: list[Restaurant]) -> list[Restaurant]:
        """Drop duplicate listings (same name/location/address), keeping the first.

        The source dataset repeats a restaurant once per `listed_in(type)`
        category, so the same place would otherwise appear several times.
        """
        seen: set[tuple[str, str, str]] = set()
        unique: list[Restaurant] = []
        for restaurant in restaurants:
            key = (
                normalize_key(restaurant.name),
                normalize_key(restaurant.location),
                normalize_key(restaurant.address),
            )
            if key in seen:
                continue
            seen.add(key)
            unique.append(restaurant)
        return unique

    @staticmethod
    def _matches_location(
        restaurant: Restaurant, location_key: str, exact: bool
    ) -> bool:
        """Match on the restaurant's own area only.

        `city` (the dataset's ``listed_in(city)``) and `address` are deliberately
        ignored: they list a restaurant under neighbouring areas it is not in.
        """
        if not location_key:
            return False
        area = normalize_key(restaurant.location)
        if not area:
            return False
        return area == location_key if exact else location_key in area

    @staticmethod
    def _matches_cuisine(restaurant: Restaurant, cuisine_key: str) -> bool:
        if not cuisine_key:
            return True
        for cuisine in restaurant.cuisines:
            key = normalize_key(cuisine)
            if cuisine_key == key or cuisine_key in key or key in cuisine_key:
                return True
        return False

    @staticmethod
    def _matches_rating(restaurant: Restaurant, min_rating: float) -> bool:
        if restaurant.rating is None:
            return False
        return restaurant.rating >= min_rating

    @staticmethod
    def _matches_budget(restaurant: Restaurant, budget: BudgetBand) -> bool:
        return restaurant.budget_band == budget
