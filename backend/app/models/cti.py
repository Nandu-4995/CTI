"""Cyber Threat Intelligence models: local indicator DB + enrichment results."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import CtiEnrichmentStatus, IndicatorReputation, IndicatorType
from app.db.base import Base, make_enum

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.incident import Incident


class CtiIndicator(Base):
    """A locally stored threat indicator (works offline / as fallback)."""

    __tablename__ = "cti_indicators"
    __table_args__ = (
        UniqueConstraint("indicator", "indicator_type", "source", name="uq_cti_indicator_source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    indicator: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    indicator_type: Mapped[IndicatorType] = mapped_column(
        make_enum(IndicatorType, name="indicator_type"), nullable=False
    )
    reputation: Mapped[IndicatorReputation] = mapped_column(
        make_enum(IndicatorReputation, name="indicator_reputation"),
        nullable=False,
        default=IndicatorReputation.UNKNOWN,
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    source: Mapped[str] = mapped_column(String(128), nullable=False, default="local")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    sightings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    tags: Mapped[list | None] = mapped_column(JSON, default=list)
    description: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<CtiIndicator {self.indicator_type.value} {self.indicator} [{self.reputation.value}]>"


class CtiEnrichment(Base):
    """The result of enriching one indicator against one provider."""

    __tablename__ = "cti_enrichments"

    id: Mapped[int] = mapped_column(primary_key=True)
    indicator: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    indicator_type: Mapped[IndicatorType] = mapped_column(
        make_enum(IndicatorType, name="indicator_type"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="local")
    status: Mapped[CtiEnrichmentStatus] = mapped_column(
        make_enum(CtiEnrichmentStatus, name="cti_enrichment_status"),
        nullable=False,
        index=True,
    )
    reputation: Mapped[IndicatorReputation | None] = mapped_column(
        make_enum(IndicatorReputation, name="indicator_reputation")
    )
    # Provider-specific payload (scores, tags, references, ...).
    result: Mapped[dict | None] = mapped_column(JSON)
    duration_ms: Mapped[float | None] = mapped_column(Float)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True
    )

    alert_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("alerts.id", ondelete="CASCADE"), index=True
    )
    incident_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("incidents.id", ondelete="SET NULL"), index=True
    )

    alert: Mapped[Alert | None] = relationship(back_populates="cti_enrichments")
    incident: Mapped[Incident | None] = relationship(back_populates="cti_enrichments")

    def __repr__(self) -> str:
        return f"<CtiEnrichment {self.indicator} via {self.provider} [{self.status.value}]>"
