"""Application configuration loaded from defaults + environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import AliasChoices, Field, ValidationInfo, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS_PATH = PROJECT_ROOT / "config" / "defaults.yaml"


def _load_yaml_defaults() -> dict[str, Any]:
    if not DEFAULTS_PATH.exists():
        return {}
    with DEFAULTS_PATH.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {DEFAULTS_PATH}")
    return data


def _flattened_defaults() -> dict[str, Any]:
    """Map nested YAML into Settings field names."""
    raw = _load_yaml_defaults()
    dataset = raw.get("dataset") or {}
    recommendation = raw.get("recommendation") or {}
    budget = raw.get("budget") or {}
    llm = raw.get("llm") or {}
    prompt = raw.get("prompt") or {}
    deploy = raw.get("deploy") or {}
    return {
        "hf_dataset_id": dataset.get("hf_dataset_id"),
        "dataset_cache_dir": dataset.get("cache_dir"),
        "max_candidates": recommendation.get("max_candidates"),
        "default_top_k": recommendation.get("default_top_k"),
        "max_results": recommendation.get("max_results"),
        "budget_low_max": budget.get("low_max"),
        "budget_medium_max": budget.get("medium_max"),
        "llm_enabled": llm.get("enabled"),
        "llm_provider": llm.get("provider"),
        "llm_model": llm.get("model"),
        "llm_base_url": llm.get("base_url"),
        "llm_temperature": llm.get("temperature"),
        "llm_max_tokens": llm.get("max_tokens"),
        "llm_timeout_seconds": llm.get("timeout_seconds"),
        "prompt_version": prompt.get("version"),
        "prompt_templates_dir": prompt.get("templates_dir"),
        "cors_origins": deploy.get("cors_origins"),
        "serve_spa": deploy.get("serve_spa"),
    }


class YamlConfigSettingsSource(PydanticBaseSettingsSource):
    """Lowest-priority source: config/defaults.yaml."""

    def get_field_value(self, field: Any, field_name: str) -> tuple[Any, str, bool]:
        value = _flattened_defaults().get(field_name)
        return value, field_name, False

    def __call__(self) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for field_name in self.settings_cls.model_fields:
            value, _key, _is_complex = self.get_field_value(None, field_name)
            if value is not None:
                values[field_name] = value
        return values


class Settings(BaseSettings):
    """Runtime settings. Priority: init > env > .env > defaults.yaml > field defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Dataset
    hf_dataset_id: str = Field(default="ManikaSaini/zomato-restaurant-recommendation")
    dataset_cache_dir: str = Field(default="data/cache")

    # Recommendation caps
    # max_candidates = how many restaurants the LLM ranks; max_results = most
    # restaurants a single response may return (extras follow in rating order).
    max_candidates: int = Field(default=20, ge=1)
    max_results: int = Field(default=100, ge=1)
    default_top_k: int = Field(default=5, ge=1)

    # Budget thresholds (cost_for_two)
    budget_low_max: int = Field(default=300, ge=0)
    budget_medium_max: int = Field(default=700, ge=0)

    # LLM (Groq)
    llm_enabled: bool = Field(default=False)
    llm_provider: str = Field(default="groq")
    llm_model: str = Field(default="openai/gpt-oss-20b")
    llm_base_url: str = Field(default="https://api.groq.com/openai/v1")
    llm_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_API_KEY", "GROQ_API_KEY", "llm_api_key"),
    )
    llm_temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    llm_max_tokens: int = Field(default=4096, ge=1)
    llm_timeout_seconds: int = Field(default=30, ge=1)

    # Prompt
    prompt_version: str = Field(default="v1")
    prompt_templates_dir: str = Field(default="prompts")

    # Deploy / HTTP
    # Comma-separated browser origins allowed by CORS (Vercel + local Vite).
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
    )
    # When false, FastAPI does not mount web/dist (Vercel owns the SPA).
    serve_spa: bool = Field(default=True)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            YamlConfigSettingsSource(settings_cls),
            file_secret_settings,
        )

    @field_validator("budget_medium_max")
    @classmethod
    def medium_must_exceed_low(cls, value: int, info: ValidationInfo) -> int:
        low = info.data.get("budget_low_max")
        if low is not None and value <= low:
            raise ValueError("budget_medium_max must be greater than budget_low_max")
        return value

    @property
    def dataset_cache_path(self) -> Path:
        path = Path(self.dataset_cache_dir)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path

    @property
    def prompt_templates_path(self) -> Path:
        path = Path(self.prompt_templates_dir)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def ensure_runtime_dirs(self) -> None:
        self.dataset_cache_path.mkdir(parents=True, exist_ok=True)
        self.prompt_templates_path.mkdir(parents=True, exist_ok=True)

    @property
    def resolved_llm_api_key(self) -> str | None:
        key = (self.llm_api_key or "").strip()
        return key or None

    def public_dict(self) -> dict[str, Any]:
        """Safe snapshot for logging/CLI (never includes API key)."""
        return {
            "hf_dataset_id": self.hf_dataset_id,
            "dataset_cache_dir": str(self.dataset_cache_path),
            "max_candidates": self.max_candidates,
            "max_results": self.max_results,
            "default_top_k": self.default_top_k,
            "budget_low_max": self.budget_low_max,
            "budget_medium_max": self.budget_medium_max,
            "llm_enabled": self.llm_enabled,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
            "llm_base_url": self.llm_base_url,
            "llm_api_key_set": bool(self.resolved_llm_api_key),
            "llm_temperature": self.llm_temperature,
            "llm_max_tokens": self.llm_max_tokens,
            "llm_timeout_seconds": self.llm_timeout_seconds,
            "prompt_version": self.prompt_version,
            "prompt_templates_dir": str(self.prompt_templates_path),
            "cors_origins": self.cors_origin_list,
            "serve_spa": self.serve_spa,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
