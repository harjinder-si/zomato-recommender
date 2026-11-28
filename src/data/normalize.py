"""Shared string/number normalization helpers for the data layer."""

from __future__ import annotations

import math
import re
from typing import Any

_YES_VALUES = {"yes", "y", "true", "1"}
_NO_VALUES = {"no", "n", "false", "0"}
_INVALID_RATINGS = {"", "-", "new", "nan", "none", "null"}


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False


def normalize_text(value: Any) -> str | None:
    if is_missing(value):
        return None
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    return text or None


def normalize_key(value: Any) -> str:
    """Case-folded key for comparisons."""
    text = normalize_text(value)
    return text.casefold() if text else ""


def split_cuisines(value: Any) -> list[str]:
    text = normalize_text(value)
    if not text:
        return []
    parts = re.split(r"[,|/]", text)
    seen: set[str] = set()
    result: list[str] = []
    for part in parts:
        cleaned = part.strip()
        if not cleaned:
            continue
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
    return result


def parse_rating(value: Any) -> float | None:
    if is_missing(value):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number):
            return None
        return number if 0.0 <= number <= 5.0 else None

    text = str(value).strip()
    if text.casefold() in _INVALID_RATINGS:
        return None
    # Formats: "4.1/5", "4.1 / 5", "4.1"
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None
    number = float(match.group(1))
    if number > 5.0 and "/" in text:
        # Unexpected scale; keep None rather than inventing
        return None
    if not 0.0 <= number <= 5.0:
        return None
    return number


def parse_cost(value: Any) -> float | None:
    if is_missing(value):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number) or number < 0:
            return None
        return number

    text = str(value).strip()
    # Remove currency symbols and thousand separators: "1,200", "₹800"
    text = text.replace(",", "")
    text = re.sub(r"[^\d.]", "", text)
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if number < 0:
        return None
    return number


def parse_votes(value: Any) -> int | None:
    if is_missing(value):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and math.isnan(value):
            return None
        return int(value)
    text = str(value).strip().replace(",", "")
    if not text.isdigit():
        return None
    return int(text)


def parse_yes_no(value: Any) -> bool | None:
    if is_missing(value):
        return None
    key = str(value).strip().casefold()
    if key in _YES_VALUES:
        return True
    if key in _NO_VALUES:
        return False
    return None


def truncate_text(value: Any, max_chars: int = 500) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"
