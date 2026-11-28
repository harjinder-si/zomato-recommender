"""Transform raw Hugging Face rows into canonical Restaurant models."""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from data.budget import map_cost_to_budget_band
from data.normalize import (
    normalize_text,
    parse_cost,
    parse_rating,
    parse_votes,
    parse_yes_no,
    split_cuisines,
    truncate_text,
)
from domain.models import Restaurant

# Dataset column names from ManikaSaini/zomato-restaurant-recommendation
COL_NAME = "name"
COL_LOCATION = "location"
COL_CITY = "listed_in(city)"
COL_ADDRESS = "address"
COL_CUISINES = "cuisines"
COL_COST = "approx_cost(for two people)"
COL_RATE = "rate"
COL_VOTES = "votes"
COL_REST_TYPE = "rest_type"
COL_DISH_LIKED = "dish_liked"
COL_ONLINE = "online_order"
COL_BOOK = "book_table"
COL_REVIEWS = "reviews_list"

REQUIRED_COLUMNS = (COL_NAME,)


class Preprocessor:
    def __init__(self, *, low_max: float, medium_max: float) -> None:
        self.low_max = low_max
        self.medium_max = medium_max

    def process_rows(self, rows: Iterable[Mapping[str, Any]]) -> list[Restaurant]:
        restaurants: list[Restaurant] = []
        for index, row in enumerate(rows):
            restaurant = self.process_row(row, index=index)
            if restaurant is not None:
                restaurants.append(restaurant)
        return restaurants

    def process_row(self, row: Mapping[str, Any], *, index: int) -> Restaurant | None:
        name = normalize_text(row.get(COL_NAME))
        if not name:
            return None

        location = normalize_text(row.get(COL_LOCATION)) or ""
        city = normalize_text(row.get(COL_CITY))
        address = normalize_text(row.get(COL_ADDRESS))
        cuisines = split_cuisines(row.get(COL_CUISINES))
        cost_for_two = parse_cost(row.get(COL_COST))
        rating = parse_rating(row.get(COL_RATE))
        budget_band = map_cost_to_budget_band(
            cost_for_two,
            low_max=self.low_max,
            medium_max=self.medium_max,
        )

        return Restaurant(
            id=str(index),
            name=name,
            location=location,
            city=city,
            address=address,
            cuisines=cuisines,
            cost_for_two=cost_for_two,
            budget_band=budget_band,
            rating=rating,
            votes=parse_votes(row.get(COL_VOTES)),
            rest_type=normalize_text(row.get(COL_REST_TYPE)),
            dish_liked=normalize_text(row.get(COL_DISH_LIKED)),
            online_order=parse_yes_no(row.get(COL_ONLINE)),
            book_table=parse_yes_no(row.get(COL_BOOK)),
            reviews_excerpt=truncate_text(row.get(COL_REVIEWS), max_chars=400),
            raw=None,
        )
