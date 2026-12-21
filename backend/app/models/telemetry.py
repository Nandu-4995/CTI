"""Network telemetry model.

One row per parsed network event (Zeek conn/dns/http/ssl/ssh record, Scapy
packet summary, or synthetic demo event). Extracted flow features live in the
`features` JSON column; the most frequently queried scalars are promoted to
real columns with indexes.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, Float, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.ml import Prediction


class NetworkEvent(Base, TimestampMixin):
    """A single normalized network/security telemetry event."""

    __tablename__ = "network_events"
    __table_args__ = (
        Index("ix_network_events_src_ts", "source_ip", "timestamp"),
        Index("ix_network_events_dst_ts", "destination_ip", "timestamp"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Unique, deterministic id (uuid4 hex) so replays/deduplication are safe.
    event_uid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    source_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    destination_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    source_port: Mapped[int | None] = mapped_column(Integer)
    destination_port: Mapped[int | None] = mapped_column(Integer)
    protocol: Mapped[str] = mapped_column(String(16), nullable=False)  # TCP/UDP/ICMP/...

    # Origin of the event: conn | dns | http | ssl | ssh | scapy | synthetic
    telemetry_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    # Promoted flow statistics (also present inside `features`).
    flow_duration: Mapped[float | None] = mapped_column(Float)  # seconds
    packet_count: Mapped[int | None] = mapped_column(Integer)
    byte_count: Mapped[int | None] = mapped_column(BigInteger)
    packet_rate: Mapped[float | None] = mapped_column(Float)  # packets/sec
    byte_rate: Mapped[float | None] = mapped_column(Float)  # bytes/sec

    # Full extracted feature vector (Phase 5 feature extraction pipeline).
    features: Mapped[dict | None] = mapped_column(JSON)
    # Sanitized raw telemetry record for forensics (never raw packets).
    raw_record: Mapped[dict | None] = mapped_column(JSON)

    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="network_event", cascade="all, delete-orphan"
    )
    alerts: Mapped[list[Alert]] = relationship(back_populates="network_event")

    def __repr__(self) -> str:
        return f"<NetworkEvent {self.event_uid} {self.source_ip}->{self.destination_ip}>"
