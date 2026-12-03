"""FastAPI app — Vite SPA + preference → Groq-ranked recommendations."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.settings import Settings, get_settings
from domain.models import CandidateListResult, RecommendationResult, UserPreferences
from services.factory import build_recommendation_service
from services.recommendation_service import RecommendationService

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_DIST = REPO_ROOT / "web" / "dist"


def create_app(
    *,
    settings: Settings | None = None,
    service: RecommendationService | None = None,
    load_catalog: bool = True,
) -> FastAPI:
    """Build the API. Pass ``service`` in tests to skip dataset loading."""

    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        runtime = settings or get_settings()
        runtime.ensure_runtime_dirs()
        app.state.settings = runtime
        if service is not None:
            app.state.service = service
        elif load_catalog:
            app.state.service = build_recommendation_service(runtime)
        else:
            raise RuntimeError("create_app requires service when load_catalog=False")
        yield

    app = FastAPI(
        title="Zomato Recommender",
        description=(
            "Phase 4: Vite React UI for preference → hard filters → Groq ranking "
            "(falls back to rating sort if LLM is off or fails)."
        ),
        version="0.5.1",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health(request: Request) -> dict[str, Any]:
        runtime: Settings = request.app.state.settings
        return {
            "status": "ok",
            "phase": 4,
            "llm_enabled": runtime.llm_enabled,
            "llm_provider": runtime.llm_provider,
            "llm_model": runtime.llm_model,
            "llm_api_key_set": bool(runtime.resolved_llm_api_key),
            "default_top_k": runtime.default_top_k,
            "max_candidates": runtime.max_candidates,
            "max_results": runtime.max_results,
        }

    @app.get("/api/meta")
    def meta(request: Request) -> dict[str, Any]:
        """Catalog metadata for the preference form (locations dropdown)."""
        svc: RecommendationService = request.app.state.service
        return {"locations": svc.list_locations()}

    @app.post("/api/candidates", response_model=CandidateListResult)
    def list_candidates(
        preferences: UserPreferences, request: Request
    ) -> CandidateListResult:
        svc: RecommendationService = request.app.state.service
        return svc.list_candidates(preferences)

    @app.post("/api/recommend", response_model=RecommendationResult)
    def recommend(
        preferences: UserPreferences, request: Request
    ) -> RecommendationResult:
        svc: RecommendationService = request.app.state.service
        return svc.recommend(preferences)

    spa_ready = (
        cfg.serve_spa
        and WEB_DIST.is_dir()
        and (WEB_DIST / "index.html").is_file()
    )

    if spa_ready:
        assets_dir = WEB_DIST / "assets"
        if assets_dir.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="vite-assets",
            )

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(WEB_DIST / "index.html")

        @app.get("/favicon.svg")
        def favicon() -> FileResponse:
            path = WEB_DIST / "favicon.svg"
            if not path.is_file():
                raise HTTPException(status_code=404, detail="favicon not found")
            return FileResponse(path)

        @app.get("/{full_path:path}")
        def spa_fallback(full_path: str) -> FileResponse:
            candidate = (WEB_DIST / full_path).resolve()
            try:
                candidate.relative_to(WEB_DIST.resolve())
            except ValueError as exc:
                raise HTTPException(status_code=404, detail="Not found") from exc
            if candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(WEB_DIST / "index.html")

    else:

        @app.get("/")
        def api_root() -> dict[str, str]:
            if not cfg.serve_spa:
                return {
                    "message": "Zomato Recommender API (SPA served separately)",
                    "health": "/health",
                    "docs": "/docs",
                }
            return {
                "message": (
                    "Frontend not built. Run: cd web && npm install && npm run build"
                ),
            }

    return app


app = create_app()
