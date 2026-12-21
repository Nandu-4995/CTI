"""Shared FastAPI dependencies.

Phase 2 will add `get_current_user` / `require_permission` here for JWT + RBAC.
"""

from __future__ import annotations

from app.db.session import get_db

__all__ = ["get_db"]
