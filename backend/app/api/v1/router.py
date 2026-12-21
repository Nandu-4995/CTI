"""Versioned API router (`/api/v1`)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import health, ws

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(ws.router)

__all__ = ["api_router"]
