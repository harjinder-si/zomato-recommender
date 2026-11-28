"""Inspect dataset distributions and sample hard-filter results (Phase 1)."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from typing import Iterable

from app.settings import get_settings
from data.factory import build_repository, load_restaurants
from domain.models import BudgetBand, Restaurant, UserPreferences


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_values) - 1)
    if f == c:
        return sorted_values[f]
    return sorted_values[f] + (sorted_values[c] - sorted_values[f]) * (k - f)


def _cost_stats(restaurants: Iterable[Restaurant]) -> dict:
    costs = sorted(r.cost_for_two for r in restaurants if r.cost_for_two is not None)
    if not costs:
        return {"count": 0}
    return {
        "count": len(costs),
        "min": costs[0],
        "p33": round(_percentile(costs, 33), 2),
        "p50": round(_percentile(costs, 50), 2),
        "p66": round(_percentile(costs, 66), 2),
        "max": costs[-1],
        "mean": round(statistics.fmean(costs), 2),
    }


def _top_counts(values: Iterable[str], *, limit: int = 15) -> list[dict]:
    counter: Counter[str] = Counter(v for v in values if v)
    return [{"value": name, "count": count} for name, count in counter.most_common(limit)]


def summarize(restaurants: list[Restaurant], settings) -> dict:
    bands = Counter(r.budget_band.value for r in restaurants if r.budget_band is not None)
    rated = sum(1 for r in restaurants if r.rating is not None)
    return {
        "total_restaurants": len(restaurants),
        "with_rating": rated,
        "with_cost": sum(1 for r in restaurants if r.cost_for_two is not None),
        "budget_thresholds": {
            "low_max": settings.budget_low_max,
            "medium_max": settings.budget_medium_max,
            "note": "low: cost<=low_max; medium: low_max<cost<=medium_max; high: cost>medium_max",
        },
        "budget_band_counts": dict(bands),
        "cost_stats": _cost_stats(restaurants),
        "top_locations": _top_counts(r.location for r in restaurants),
        "top_cities_listed": _top_counts(r.city or "" for r in restaurants),
        "top_cuisines": _top_counts(c for r in restaurants for c in r.cuisines),
    }


def sample_filter(repo, prefs: UserPreferences, *, limit: int) -> tuple[list[dict], int]:
    matches = repo.find_matching(prefs)
    sample = matches[:limit]
    rows = [
        {
            "id": r.id,
            "name": r.name,
            "location": r.location,
            "cuisines": r.cuisines,
            "rating": r.rating,
            "cost_for_two": r.cost_for_two,
            "budget_band": r.budget_band.value if r.budget_band else None,
        }
        for r in sample
    ]
    return rows, len(matches)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect Zomato dataset (Phase 1)")
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="Rebuild processed JSONL from the local CSV (does not re-download)",
    )
    parser.add_argument("--location", default="Banashankari")
    parser.add_argument("--budget", default="medium", choices=[b.value for b in BudgetBand])
    parser.add_argument("--cuisine", default="Italian")
    parser.add_argument("--min-rating", type=float, default=4.0)
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    settings = get_settings()
    restaurants = load_restaurants(settings, force_refresh=args.force_refresh)
    summary = summarize(restaurants, settings)
    print("=== Dataset summary ===")
    print(json.dumps(summary, indent=2))

    repo = build_repository(settings, restaurants=restaurants)
    prefs = UserPreferences(
        location=args.location,
        budget=BudgetBand(args.budget),
        cuisine=args.cuisine,
        min_rating=args.min_rating,
    )
    rows, total = sample_filter(repo, prefs, limit=args.limit)
    print("\n=== Sample hard-filter matches ===")
    print(
        json.dumps(
            {
                "preferences": prefs.model_dump(),
                "match_count": total,
                "sample": rows,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
