"""Load and cache the Zomato Hugging Face dataset."""

from __future__ import annotations

import csv
import json
import logging
import sys
from pathlib import Path
from typing import Any, Mapping

from huggingface_hub import hf_hub_download

from data.preprocessor import REQUIRED_COLUMNS, Preprocessor
from domain.models import Restaurant

logger = logging.getLogger(__name__)

PROCESSED_FILENAME = "restaurants.jsonl"
META_FILENAME = "restaurants.meta.json"
RAW_CSV_FILENAME = "zomato.csv"

# reviews_list can exceed the default CSV field size
csv.field_size_limit(min(sys.maxsize, 16 * 1024 * 1024))



class DatasetLoadError(RuntimeError):
    """Raised when the dataset cannot be loaded or is missing required columns."""


class DatasetLoader:
    """
    Downloads the HF dataset CSV into a local cache, preprocesses rows, and stores
    a processed JSONL artifact for faster subsequent loads.
    """

    def __init__(
        self,
        *,
        dataset_id: str,
        cache_dir: Path,
        preprocessor: Preprocessor,
    ) -> None:
        self.dataset_id = dataset_id
        self.cache_dir = Path(cache_dir)
        self.preprocessor = preprocessor
        self.hf_cache_dir = self.cache_dir / "huggingface"
        self.raw_csv_path = self.cache_dir / RAW_CSV_FILENAME
        self.processed_path = self.cache_dir / PROCESSED_FILENAME
        self.meta_path = self.cache_dir / META_FILENAME

    def load(self, *, force_refresh: bool = False) -> list[Restaurant]:
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        if not force_refresh and self._processed_cache_valid():
            logger.info("Loading restaurants from processed cache: %s", self.processed_path)
            return self._read_processed_cache()

        logger.info("Building restaurant catalog from raw CSV (%s)", self.dataset_id)
        rows = self._load_raw_rows(redownload=False)
        self._validate_schema(rows)
        restaurants = self.preprocessor.process_rows(rows)
        self._write_processed_cache(restaurants)
        logger.info("Cached %s processed restaurants to %s", len(restaurants), self.processed_path)
        return restaurants

    def _load_raw_rows(self, *, redownload: bool) -> list[dict[str, Any]]:
        csv_path = self._ensure_raw_csv(redownload=redownload)
        rows: list[dict[str, Any]] = []
        try:
            with csv_path.open(newline="", encoding="utf-8", errors="replace") as fh:
                reader = csv.DictReader(fh)
                if not reader.fieldnames:
                    raise DatasetLoadError(f"CSV at {csv_path} has no header row")
                for row in reader:
                    rows.append(dict(row))
        except csv.Error as exc:
            if rows:
                logger.warning(
                    "Stopped reading CSV early after %s rows (likely truncated download): %s",
                    len(rows),
                    exc,
                )
            else:
                raise DatasetLoadError(f"Failed to parse dataset CSV at {csv_path}") from exc
        except OSError as exc:
            raise DatasetLoadError(f"Failed to read dataset CSV at {csv_path}") from exc

        if not rows:
            raise DatasetLoadError(f"No rows parsed from {csv_path}")
        return rows

    def _ensure_raw_csv(self, *, redownload: bool) -> Path:
        if self.raw_csv_path.exists() and not redownload:
            logger.info("Using local dataset CSV: %s", self.raw_csv_path)
            return self.raw_csv_path

        self.hf_cache_dir.mkdir(parents=True, exist_ok=True)
        try:
            downloaded = hf_hub_download(
                repo_id=self.dataset_id,
                repo_type="dataset",
                filename=RAW_CSV_FILENAME,
                cache_dir=str(self.hf_cache_dir),
                force_download=redownload,
            )
        except Exception as exc:  # noqa: BLE001 - surface actionable load errors
            if self.raw_csv_path.exists():
                logger.warning(
                    "Download failed (%s); falling back to existing CSV at %s",
                    exc,
                    self.raw_csv_path,
                )
                return self.raw_csv_path
            raise DatasetLoadError(
                f"Failed to download '{RAW_CSV_FILENAME}' from '{self.dataset_id}'. "
                "Check network access, or place the CSV at "
                f"{self.raw_csv_path}."
            ) from exc

        source = Path(downloaded)
        if source.resolve() != self.raw_csv_path.resolve():
            self.raw_csv_path.write_bytes(source.read_bytes())
        return self.raw_csv_path

    def _validate_schema(self, rows: list[Mapping[str, Any]]) -> None:
        if not rows:
            raise DatasetLoadError(f"Dataset '{self.dataset_id}' has no rows")
        available = list(rows[0].keys())
        missing = [col for col in REQUIRED_COLUMNS if col not in available]
        if missing:
            raise DatasetLoadError(
                f"Dataset '{self.dataset_id}' missing required columns: {missing}. "
                f"Available: {available}"
            )

    def _processed_cache_valid(self) -> bool:
        if not self.processed_path.exists() or not self.meta_path.exists():
            return False
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        return (
            meta.get("dataset_id") == self.dataset_id
            and meta.get("low_max") == self.preprocessor.low_max
            and meta.get("medium_max") == self.preprocessor.medium_max
        )

    def _read_processed_cache(self) -> list[Restaurant]:
        restaurants: list[Restaurant] = []
        try:
            with self.processed_path.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    restaurants.append(Restaurant.model_validate_json(line))
        except (OSError, ValueError) as exc:
            raise DatasetLoadError(
                f"Processed cache at {self.processed_path} is corrupted. "
                "Delete it or call load(force_refresh=True)."
            ) from exc
        return restaurants

    def _write_processed_cache(self, restaurants: list[Restaurant]) -> None:
        tmp_path = self.processed_path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            for restaurant in restaurants:
                # Exclude bulky/optional raw payload from cache
                payload = restaurant.model_dump(exclude={"raw"})
                fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        tmp_path.replace(self.processed_path)

        meta: dict[str, Any] = {
            "dataset_id": self.dataset_id,
            "count": len(restaurants),
            "low_max": self.preprocessor.low_max,
            "medium_max": self.preprocessor.medium_max,
        }
        self.meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
