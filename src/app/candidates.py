"""CLI: submit preferences and print a Phase 2 candidate shortlist (no LLM)."""

from __future__ import annotations

import argparse
import json
import sys

from app.settings import get_settings
from domain.models import BudgetBand, UserPreferences
from services.factory import build_recommendation_service


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="List hard-filtered restaurant candidates (Phase 2, no LLM)."
    )
    parser.add_argument("--location", default="Banashankari")
    parser.add_argument(
        "--cuisine",
        default=None,
        help="Optional cuisine filter (omit to match any cuisine).",
    )
    parser.add_argument(
        "--budget",
        choices=[b.value for b in BudgetBand],
        default=BudgetBand.MEDIUM.value,
    )
    parser.add_argument("--min-rating", type=float, default=4.0)
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--additional-preferences", default=None)
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="Rebuild processed restaurant cache before filtering.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()

    try:
        preferences = UserPreferences(
            location=args.location,
            cuisine=args.cuisine,
            budget=BudgetBand(args.budget),
            min_rating=args.min_rating,
            top_k=args.top_k,
            additional_preferences=args.additional_preferences,
        )
    except Exception as exc:  # pydantic ValidationError and ValueError
        print(f"Invalid preferences: {exc}", file=sys.stderr)
        return 2

    service = build_recommendation_service(
        settings, force_refresh=args.force_refresh
    )
    result = service.list_candidates(preferences)
    print(json.dumps(result.model_dump(mode="json"), indent=2))

    if result.total_matches == 0:
        print(f"\n{result.message}", file=sys.stderr)
        return 0

    print(
        f"\nShowing {result.returned} of {result.total_matches} "
        f"matches (top_k={result.top_k}, mode={result.mode}).",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
