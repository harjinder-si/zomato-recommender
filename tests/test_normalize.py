"""Phase 1: preprocessing helpers for messy dataset values."""

from __future__ import annotations

from data.normalize import parse_cost, parse_rating, parse_votes, split_cuisines


def test_parse_rating_formats() -> None:
    assert parse_rating("4.1/5") == 4.1
    assert parse_rating("3.8 / 5") == 3.8
    assert parse_rating(4.0) == 4.0
    assert parse_rating("NEW") is None
    assert parse_rating("-") is None
    assert parse_rating(None) is None
    assert parse_rating("") is None


def test_parse_cost_with_commas_and_currency() -> None:
    assert parse_cost("800") == 800.0
    assert parse_cost("1,200") == 1200.0
    assert parse_cost("₹1,500") == 1500.0
    assert parse_cost(None) is None
    assert parse_cost("") is None


def test_split_cuisines() -> None:
    assert split_cuisines("Italian, Chinese") == ["Italian", "Chinese"]
    assert split_cuisines(" Cafe | Mexican ") == ["Cafe", "Mexican"]
    assert split_cuisines(None) == []


def test_parse_votes() -> None:
    assert parse_votes(775) == 775
    assert parse_votes("2,556") == 2556
    assert parse_votes(None) is None
