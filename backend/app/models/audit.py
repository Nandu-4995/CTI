"""Append-only audit log.

Application rules:
- Rows are only INSERTed (no update/delete paths exist in the API).
- Every security-sensitive operation writes one row here (Rule 9/10).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import AuditResult
from app.db.base import Base, make_enum


class AuditLog(Base):
    """Immutable record of a security-sensitive action."""

    __tablename__ = "audit_logs"

    # BIGSERIAL on PostgreSQL for high-volume audit trails; plain INTEGER on
    # SQLite (which only auto-increments INTEGER primary keys).
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True
    )
    # Username or "system" for automated actions.
    actor: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    actor_id: Mapped[int | None] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    resource: Mapped[str | None] = mapped_column(String(64))
    resource_id: Mapped[str | None] = mapped_column(String(64))
    result: Mapped[AuditResult] = mapped_column(
        make_enum(AuditResult, name="audit_result"),
        nullable=False,
        default=AuditResult.SUCCESS,
    )
    ip_address: Mapped[str | None] = mapped_column(String(45))
    # Structured details (JSON) — never secrets.
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.actor}:{self.action} [{self.result.value}]>"
