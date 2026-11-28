"""Phase 1: processed cache round-trip without Hugging Face."""

from __future__ import annotations

from pathlib import Path

from data.loader import DatasetLoader
from data.preprocessor import Preprocessor
from domain.models import BudgetBand, Restaurant


class _FakeLoader(DatasetLoader):
    """Stub raw CSV load so cache tests stay offline."""

    def __init__(self, *args, rows: list[dict], **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._rows = rows
        self.raw_load_calls = 0

    def _load_raw_rows(self, *, redownload: bool = False):  # type: ignore[override]
        self.raw_load_calls += 1
        return self._rows


def test_processed_cache_used_on_second_load(tmp_path: Path) -> None:
    rows = [
        {
            "name": "Cache Cafe",
            "location": "Banashankari",
            "cuisines": "Cafe, Italian",
            "approx_cost(for two people)": "500",
            "rate": "4.0/5",
        }
    ]
    loader = _FakeLoader(
        dataset_id="test/dataset",
        cache_dir=tmp_path,
        preprocessor=Preprocessor(low_max=300, medium_max=500),
        rows=rows,
    )

    first = loader.load(force_refresh=True)
    assert loader.raw_load_calls == 1
    assert len(first) == 1
    assert first[0].budget_band == BudgetBand.MEDIUM

    second = loader.load(force_refresh=False)
    assert loader.raw_load_calls == 1  # no second raw fetch
    assert isinstance(second[0], Restaurant)
    assert second[0].name == "Cache Cafe"
