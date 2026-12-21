"""Key/value system settings (runtime-configurable, admin-editable).

Settings seeded on first start provide safe defaults; the admin UI (Phase 10)
edits them at runtime and every change is audit-logged. Values are JSON so
booleans, numbers, objects, and lists are all representable.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column


from app.db.base import Base


class SystemSetting(Base):
    """A single runtime configuration entry."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[dict | list | int | float | bool | str | None] = mapped_column(
        JSON, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)
    updated_by: Mapped[str | None] = mapped_column(String(128))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def __repr__(self) -> str:
        return f"<SystemSetting {self.key}={self.value!r}>"
