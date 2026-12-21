"""Response schemas for health endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Service liveness payload."""

    status: str = Field(description="'ok' when the process is serving requests")
    service: str
    version: str
    environment: str
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """Database connectivity payload."""

    status: str = Field(description="'healthy' or 'unhealthy'")
    database: str
    latency_ms: float
    error: str | None = Field(
        default=None, description="Connection error message when unhealthy"
    )
