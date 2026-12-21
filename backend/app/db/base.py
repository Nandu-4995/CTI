"""Declarative base, naming conventions, and column helpers."""

from __future__ import annotations

from enum import Enum as PyEnum

from sqlalchemy import MetaData
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase

# Deterministic constraint names so Alembic migrations are stable and
# portable between PostgreSQL and SQLite (used in tests).
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def make_enum(
    enum_cls: type[PyEnum],
    *,
    name: str,
    length: int = 64,
) -> SAEnum:
    """Return a portable VARCHAR-backed SQLAlchemy Enum type.

    Uses VARCHAR + CHECK (native_enum=False) so the exact same schema works
    on PostgreSQL (production) and SQLite (tests / offline development),
    avoiding database-specific enum types in migrations.
    """
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        length=length,
        validate_strings=True,
    )
