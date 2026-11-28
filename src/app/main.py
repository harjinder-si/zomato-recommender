"""CLI entrypoint — config smoke check + run pointers."""

from __future__ import annotations

import json
import sys

from app.settings import PROJECT_ROOT, get_settings


def main() -> int:
    settings = get_settings()
    settings.ensure_runtime_dirs()

    print("Zomato Recommender — Phase 4")
    print(f"Project root: {PROJECT_ROOT}")
    print("Configuration loaded:")
    print(json.dumps(settings.public_dict(), indent=2))

    if settings.llm_enabled and not settings.resolved_llm_api_key:
        print(
            "\nWarning: LLM_ENABLED=true but no Groq API key "
            "(LLM_API_KEY / GROQ_API_KEY). UI will show rating-sorted fallback.",
            file=sys.stderr,
        )

    print("\nPhase 4 OK — basic web UI is ready.")
    print("UI:   uvicorn app.api:app --reload --app-dir src")
    print("      then open http://127.0.0.1:8000/")
    print("CLI:  python -m app.recommend --location Banashankari --cuisine Italian")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
