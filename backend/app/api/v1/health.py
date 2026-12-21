"""Health and readiness endpoints."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Response

from app.core.config import get_settings
from app.schemas import DatabaseHealthResponse, HealthResponse
from app.db.session import database_health

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service liveness",
    description="Returns basic service information. Never touches the database.",
)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.project_name,
        version=settings.version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    summary="Database readiness",
    description=(
        "Executes `SELECT 1` against the configured database. "
        "Returns 503 when the database is unreachable."
    ),
)
def health_db() -> Response:
    start = time.perf_counter()
    result = database_health()
    latency_ms = (time.perf_counter() - start) * 1000
    settings = get_settings()
    # Only expose the driver name, never the full URL (may contain secrets).
    driver = settings.database_url.split("://", 1)[0]
    payload = DatabaseHealthResponse(
        status="healthy" if result["healthy"] else "unhealthy",
        database=driver,
        latency_ms=round(latency_ms, 2),
        error=result["error"],
    )
    if not result["healthy"]:
        return Response(
            content=payload.model_dump_json(),
            status_code=503,
            media_type="application/json",
        )
    return Response(content=payload.model_dump_json(), media_type="application/json")
