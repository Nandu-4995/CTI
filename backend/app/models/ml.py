"""Machine-learning models: versioned artifacts, metrics, and predictions."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import ModelAlgorithm, ModelStatus, SeverityLevel
from app.db.base import Base, make_enum
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.explanation import ShapExplanation
    from app.models.telemetry import NetworkEvent
    from app.models.user import User


class ModelVersion(Base, TimestampMixin):
    """A versioned, immutable-after-training ML model artifact."""

    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_model_versions_name_version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    algorithm: Mapped[ModelAlgorithm] = mapped_column(
        make_enum(ModelAlgorithm, name="model_algorithm"), nullable=False, index=True
    )
    # "binary" (benign/malicious) or "multiclass" (per attack category)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False, default="multiclass")
    dataset_name: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[ModelStatus] = mapped_column(
        make_enum(ModelStatus, name="model_status"),
        nullable=False,
        default=ModelStatus.INACTIVE,
        index=True,
    )

    # Training metadata
    feature_list: Mapped[list | None] = mapped_column(JSON)  # ordered feature names
    hyperparameters: Mapped[dict | None] = mapped_column(JSON)
    training_rows: Mapped[int | None] = mapped_column(Integer)
    artifact_path: Mapped[str | None] = mapped_column(String(512))
    notes: Mapped[str | None] = mapped_column(String)
    trained_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    training_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    training_finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    trained_by_user: Mapped[User | None] = relationship(back_populates="trained_models")
    metrics: Mapped[list[ModelMetric]] = relationship(
        back_populates="model_version", cascade="all, delete-orphan"
    )
    predictions: Mapped[list[Prediction]] = relationship(back_populates="model_version")

    def __repr__(self) -> str:
        return f"<ModelVersion {self.name} v{self.version} ({self.algorithm.value})>"


class ModelMetric(Base):
    """A single evaluation metric (optionally per-class, per-split)."""

    __tablename__ = "model_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    model_version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("model_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)  # accuracy/f1/...
    class_name: Mapped[str | None] = mapped_column(String(64))  # per-class breakdown
    split: Mapped[str] = mapped_column(String(16), nullable=False, default="test")
    value: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    model_version: Mapped[ModelVersion] = relationship(back_populates="metrics")


class Prediction(Base):
    """The outcome of running one NetworkEvent through the active model."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    network_event_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("network_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_version_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("model_versions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    predicted_class: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_malicious: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Populated by the risk-scoring engine (Phase 7); NULL until scored.
    risk_score: Mapped[int | None] = mapped_column(Integer)
    severity: Mapped[SeverityLevel | None] = mapped_column(
        make_enum(SeverityLevel, name="severity_level")
    )

    explanation_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True
    )

    network_event: Mapped[NetworkEvent] = relationship(back_populates="predictions")
    model_version: Mapped[ModelVersion] = relationship(back_populates="predictions")
    explanation: Mapped[ShapExplanation | None] = relationship(
        back_populates="prediction", uselist=False, cascade="all, delete-orphan"
    )
    alert: Mapped[Alert | None] = relationship(
        back_populates="prediction", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Prediction {self.id} {self.predicted_class} conf={self.confidence:.2f}>"
