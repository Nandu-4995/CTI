"""Cloud resource inventory + metric history (AWS via Boto3, Phase 9)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import CloudResourceType
from app.db.base import Base, make_enum
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    pass


class CloudResource(Base, TimestampMixin):
    """A tracked cloud resource (EC2, ASG, security group, ...)."""

    __tablename__ = "cloud_resources"
    __table_args__ = (
        UniqueConstraint(
            "resource_type", "external_id", "region", name="uq_cloud_resource_external"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    resource_type: Mapped[CloudResourceType] = mapped_column(
        make_enum(CloudResourceType, name="cloud_resource_type"), nullable=False, index=True
    )
    # AWS identifier: i-0abc..., sg-..., asg-name, ...
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str | None] = mapped_column(String(64))  # running, stopped, healthy...
    region: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    # Instance type, AZ, desired/current capacity, attached rules, ...
    details: Mapped[dict | None] = mapped_column(JSON)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    metrics: Mapped[list[CloudMetric]] = relationship(
        back_populates="resource", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<CloudResource {self.resource_type.value} {self.external_id} [{self.status}]>"


class CloudMetric(Base):
    """A time-series data point from CloudWatch or the local simulator."""

    __tablename__ = "cloud_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    resource_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("cloud_resources.id", ondelete="CASCADE"), index=True
    )
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(32))
    dimensions: Mapped[dict | None] = mapped_column(JSON)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True
    )

    resource: Mapped[CloudResource | None] = relationship(back_populates="metrics")

    def __repr__(self) -> str:
        return f"<CloudMetric {self.metric_name}={self.value} {self.unit}>"
