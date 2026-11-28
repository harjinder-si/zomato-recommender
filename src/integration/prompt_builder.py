"""Build grounded ranking prompts from preferences + capped candidates."""

from __future__ import annotations

import json
from pathlib import Path

from domain.models import Restaurant, UserPreferences


class PromptBuilder:
    """Load versioned templates and compose system/user messages."""

    def __init__(self, templates_dir: Path, *, version: str = "v1") -> None:
        self._version_dir = Path(templates_dir) / version
        if not self._version_dir.is_dir():
            raise FileNotFoundError(f"Prompt version directory missing: {self._version_dir}")
        self._system = self._read("system.txt")
        self._user_template = self._read("user_template.txt")
        self._retry_suffix = self._read("retry_suffix.txt")

    def _read(self, filename: str) -> str:
        path = self._version_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing prompt template: {path}")
        return path.read_text(encoding="utf-8").strip()

    @property
    def system_prompt(self) -> str:
        return self._system

    @property
    def retry_suffix(self) -> str:
        return self._retry_suffix

    def build_user_prompt(
        self,
        preferences: UserPreferences,
        candidates: list[Restaurant],
        *,
        top_k: int,
    ) -> str:
        preferences_payload = {
            "location": preferences.location,
            "budget": preferences.budget.value,
            "cuisine": preferences.cuisine,
            "min_rating": preferences.min_rating,
            "additional_preferences": preferences.additional_preferences,
            "top_k": top_k,
        }
        candidates_payload = [
            {
                "id": restaurant.id,
                "name": restaurant.name,
                "location": restaurant.location,
                "cuisines": list(restaurant.cuisines),
                "rating": restaurant.rating,
                "cost_for_two": restaurant.cost_for_two,
                "budget_band": (
                    restaurant.budget_band.value if restaurant.budget_band else None
                ),
            }
            for restaurant in candidates
        ]
        return self._user_template.format(
            preferences_json=json.dumps(preferences_payload, ensure_ascii=False, indent=2),
            candidates_json=json.dumps(candidates_payload, ensure_ascii=False, indent=2),
            top_k=top_k,
        )

    def build(
        self,
        preferences: UserPreferences,
        candidates: list[Restaurant],
        *,
        top_k: int,
    ) -> tuple[str, str]:
        """Return (system, user) messages ready for the LLM client."""
        return (
            self.system_prompt,
            self.build_user_prompt(preferences, candidates, top_k=top_k),
        )
