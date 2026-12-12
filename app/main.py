"""FastAPI entry point serving the REST API and the built React SPA at '/'."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.routes import api_router, webhook_router
from app.config import PROJECT_ROOT, get_settings
from app.db import get_db
from app.scheduler import ScanScheduler
from app.seed import seed_demo_data
from app.sql_runner import run_sql_models

WEB_DIST_DIR = PROJECT_ROOT / "web" / "dist"


def bootstrap_app() -> ScanScheduler:
    """Initialize DB, seed deterministic demo data on first start, and compile SQL views."""
    db = get_db()
    settings = get_settings()

    count_row = db.fetch_one("SELECT COUNT(*) AS cnt FROM competitors")
    has_data = bool(count_row and int(count_row["cnt"]) > 0)
    if not has_data and (settings.app_mode.lower() != "live" and not settings.has_live_integrations()):
        seed_demo_data(db, reset=False)
    else:
        run_sql_models(db)

    scheduler = ScanScheduler(db)
    scheduler.start_if_live()
    return scheduler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    scheduler = bootstrap_app()
    app.state.scheduler = scheduler
    try:
        yield
    finally:
        scheduler.stop()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Open Trendtrack — Store Spy & Change Watcher",
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    app.include_router(webhook_router)

    # Serve built Vite assets if present
    assets_dir = WEB_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "webhooks/")):
            raise HTTPException(status_code=404, detail="Endpoint not found")

        index_file = WEB_DIST_DIR / "index.html"
        if not index_file.exists():
            return JSONResponse(
                {
                    "app": "Open Trendtrack — Store Spy & Change Watcher",
                    "status": "backend_ready",
                    "message": "Frontend not built yet. Run `cd web && npm install && npm run build` or `./start.sh`.",
                }
            )

        requested = (WEB_DIST_DIR / full_path).resolve()
        if full_path and requested.is_file() and str(requested).startswith(str(WEB_DIST_DIR.resolve())):
            return FileResponse(str(requested))
        return FileResponse(str(index_file))

    return app


app = create_app()
