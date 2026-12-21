"""FastAPI application factory.

Startup sequence:
  1. Configure structured logging
  2. (dev) Create tables from models + run idempotent seed
  3. Register middleware (CORS, security headers, request logging)
  4. Mount /api/v1 routers and exception handlers
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging

logger = logging.getLogger("app.main")


def _bootstrap_schema() -> None:
    """Create tables and seed reference data when configured to do so."""
    # Importing the model package registers every table on Base.metadata —
    # without this, create_all() would silently create nothing.
    import app.models  # noqa: F401

    settings = get_settings()
    if settings.auto_create_tables:
        from app.db.base import Base
        from app.db.session import get_engine

        Base.metadata.create_all(get_engine())
        logger.info("Database schema ensured via metadata.create_all()")
    if settings.auto_seed:
        from app.db.seed import run_seed

        run_seed()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging()
    logger.info(
        "Starting %s v%s (%s)",
        settings.project_name,
        settings.version,
        settings.environment,
    )
    if settings.dry_run_mode:
        logger.warning("DRY-RUN mode is ON — response actions will be simulated")
    if not settings.auto_response_enabled:
        logger.info("Automated response is DISABLED (alerting only)")
    _bootstrap_schema()
    yield
    logger.info("Shutting down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.project_name,
        version=settings.version,
        description=(
            "AI-driven Cyber Threat Intelligence platform combining ML detection "
            "(Random Forest + XGBoost), SHAP explainability, CTI enrichment, "
            "a custom SOAR engine, and cloud auto-scaling — with a "
            "SOC-style dashboard."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ---- CORS (explicit origins; never wildcard with credentials) ----
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- Security headers + access logging ----
    @app.middleware("http")
    async def security_and_logging(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:16])
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        # Skip noisy health probes in access logs.
        if not request.url.path.endswith("/health"):
            logger.info(
                "%s %s -> %s (%.1f ms) rid=%s",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                request_id,
            )
        return response

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/", include_in_schema=False)
    async def root():
        return {
            "service": settings.project_name,
            "version": settings.version,
            "environment": settings.environment,
            "docs": "/docs",
            "api": settings.api_v1_prefix,
            "time": datetime.now(timezone.utc).isoformat(),
        }

    return app


app = create_app()
