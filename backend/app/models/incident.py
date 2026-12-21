"""Incident model — correlated alerts with a full lifecycle."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import IncidentStatus, SeverityLevel
from app.db.base import Base, make_enum
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.cti import CtiEnrichment
    from app.models.soar import SoarAction
    from app.models.user import User


class Incident(Base, TimestampMixin):
    """A correlated security incident (NEW -> ... -> CLOSED)."""

    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Human-friendly unique code, e.g. "INC-2026-000123".
    incident_code: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)

    severity: Mapped[SeverityLevel] = mapped_column(
        make_enum(SeverityLevel, name="severity_level"),
        nullable=False,
        index=True,
    )
    status: Mapped[IncidentStatus] = mapped_column(
        make_enum(IncidentStatus, name="incident_status"),
        nullable=False,
        default=IncidentStatus.NEW,
        index=True,
    )
    attack_type: Mapped[str | None] = mapped_column(String(64), index=True)
    source_ip: Mapped[str | None] = mapped_column(String(45), index=True)
    destination_ip: Mapped[str | None] = mapped_column(String(45))
    risk_score: Mapped[int | None] = mapped_column(Integer)

    # Structured analyst notes: [{"author": "...", "note": "...", "at": "..."}]
    analyst_notes: Mapped[list | None] = mapped_column(JSON, default=list)

    assigned_to: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # ---- relationships ----
    alerts: Mapped[list[Alert]] = relationship(back_populates="incident")
    soar_actions: Mapped[list[SoarAction]] = relationship(back_populates="incident")
    cti_enrichments: Mapped[list[CtiEnrichment]] = relationship(back_populates="incident")
    assigned_to_user: Mapped[User | None] = relationship(
        back_populates="incidents_assigned",
        foreign_keys=[assigned_to],
    )
    created_by_user: Mapped[User | None] = relationship(
        foreign_keys=[created_by],
    )

    def __repr__(self) -> str:
        return f"<Incident {self.incident_code} {self.status.value}>"
