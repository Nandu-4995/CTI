"""SOAR models: playbooks, executed actions, and response policies."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import ResponseMode, SeverityLevel, SoarActionStatus
from app.db.base import Base, make_enum
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.incident import Incident


class SoarPlaybook(Base, TimestampMixin):
    """A declarative response playbook: trigger conditions + ordered steps.

    Step schema (JSON list):
        [{"type": "CREATE_ALERT", "params": {...}},
         {"type": "BLOCK_IP", "params": {"duration_minutes": 30}}, ...]

    The engine (Phase 8) executes steps through a fixed registry of action
    handlers — arbitrary shell commands are never accepted.
    """

    __tablename__ = "soar_playbooks"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # Trigger condition: risk band and/or severity band (inclusive).
    min_risk: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_risk: Mapped[int | None] = mapped_column(Integer)  # NULL = unbounded
    min_severity: Mapped[SeverityLevel | None] = mapped_column(
        make_enum(SeverityLevel, name="severity_level")
    )
    max_severity: Mapped[SeverityLevel | None] = mapped_column(
        make_enum(SeverityLevel, name="severity_level")
    )

    # Minimum ML confidence required to fire (0 = ignore confidence).
    min_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    # Require CTI reputation == MALICIOUS (used by the critical playbook).
    require_malicious_cti: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    steps: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    last_executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    actions: Mapped[list[SoarAction]] = relationship(back_populates="playbook")

    def __repr__(self) -> str:
        return f"<SoarPlaybook {self.name} [{self.min_risk}-{self.max_risk}]>"


class SoarAction(Base):
    """An executed (or simulated / pending) playbook step — fully audited."""

    __tablename__ = "soar_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    playbook_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("soar_playbooks.id", ondelete="SET NULL"), index=True
    )
    alert_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("alerts.id", ondelete="CASCADE"), index=True
    )
    incident_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("incidents.id", ondelete="SET NULL"), index=True
    )

    # Fixed vocabulary handled by the action registry (never free-form shell).
    action_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    parameters: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[SoarActionStatus] = mapped_column(
        make_enum(SoarActionStatus, name="soar_action_status"),
        nullable=False,
        default=SoarActionStatus.PENDING,
        index=True,
    )
    # True when the platform's dry-run/simulation mode was active.
    dry_run: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    result: Mapped[dict | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)

    executed_by: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    playbook: Mapped[SoarPlaybook | None] = relationship(back_populates="actions")
    alert: Mapped[Alert | None] = relationship()
    incident: Mapped[Incident | None] = relationship(back_populates="soar_actions")

    def __repr__(self) -> str:
        return f"<SoarAction {self.id} {self.action_type} [{self.status.value}]>"


class ResponsePolicy(Base, TimestampMixin):
    """Configurable, per-severity response gate (human-in-the-loop control).

    Determines whether matching threats are acted on automatically, require
    analyst approval, or only raise an alert. Admins can edit these; every
    change is audit-logged.
    """

    __tablename__ = "response_policies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    severity: Mapped[SeverityLevel] = mapped_column(
        make_enum(SeverityLevel, name="severity_level"),
        nullable=False,
        unique=True,
        index=True,
    )
    min_risk: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_risk: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    mode: Mapped[ResponseMode] = mapped_column(
        make_enum(ResponseMode, name="response_mode"),
        nullable=False,
        default=ResponseMode.ALERT_ONLY,
    )
    # Upper bound applied when a BLOCK_IP step is authorised (cost/impact guard).
    max_block_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_by: Mapped[str | None] = mapped_column(String(128))

    def __repr__(self) -> str:
        return f"<ResponsePolicy {self.severity.value} -> {self.mode.value}>"
