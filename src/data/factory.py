"""Build data-layer components from application settings."""

from __future__ import annotations

from app.settings import Settings, get_settings
from data.loader import DatasetLoader
from data.preprocessor import Preprocessor
from data.repository import RestaurantRepository
from domain.models import Restaurant


def build_preprocessor(settings: Settings | None = None) -> Preprocessor:
    cfg = settings or get_settings()
    return Preprocessor(low_max=cfg.budget_low_max, medium_max=cfg.budget_medium_max)


def build_loader(settings: Settings | None = None) -> DatasetLoader:
    cfg = settings or get_settings()
    cfg.ensure_runtime_dirs()
    return DatasetLoader(
        dataset_id=cfg.hf_dataset_id,
        cache_dir=cfg.dataset_cache_path,
        preprocessor=build_preprocessor(cfg),
    )


def load_restaurants(
    settings: Settings | None = None,
    *,
    force_refresh: bool = False,
) -> list[Restaurant]:
    return build_loader(settings).load(force_refresh=force_refresh)


def build_repository(
    settings: Settings | None = None,
    *,
    force_refresh: bool = False,
    restaurants: list[Restaurant] | None = None,
) -> RestaurantRepository:
    catalog = restaurants if restaurants is not None else load_restaurants(
        settings, force_refresh=force_refresh
    )
    return RestaurantRepository(catalog)
