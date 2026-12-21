"""Database seed tests (roles, permissions, settings, policies, admin)."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.enums import ResponseMode, UserRole
from app.core.security import hash_password, verify_password
from app.db.base import Base
from app.db.seed import ALL_PERMISSIONS, run_seed
from app.db.session import get_engine, session_scope
from app.models import Permission, ResponsePolicy, Role, SystemSetting, User


def _reset_schema() -> None:
    """Drop + recreate tables on the process-wide (in-memory) test engine."""
    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())


def test_seed_creates_reference_data() -> None:
    _reset_schema()
    summary = run_seed()

    assert summary["roles_created"] == 3
    assert summary["permissions_created"] == len(ALL_PERMISSIONS)
    assert summary["settings_created"] >= 5
    assert summary["response_policies_created"] == 4
    assert summary["admin_created"] is True

    with session_scope() as s:
        roles = {r.name for r in s.scalars(select(Role)).all()}
        assert roles == {
            UserRole.ADMIN.value,
            UserRole.SECURITY_ANALYST.value,
            UserRole.VIEWER.value,
        }

        # ADMIN holds every permission; VIEWER only the read-only subset.
        admin = next(r for r in s.scalars(select(Role)).all() if r.name == "ADMIN")
        viewer = next(r for r in s.scalars(select(Role)).all() if r.name == "VIEWER")
        assert len(admin.permissions) == len(ALL_PERMISSIONS)
        viewer_codes = {p.code for p in viewer.permissions}
        assert "dashboard.view" in viewer_codes
        assert "users.manage" not in viewer_codes
        assert "settings.manage" not in viewer_codes

        assert s.scalar(select(func.count(SystemSetting.key))) >= 5
        assert s.scalar(select(func.count(Permission.id))) == len(ALL_PERMISSIONS)

        policies = s.scalars(select(ResponsePolicy)).all()
        assert len(policies) == 4
        by_sev = {p.severity.value: p for p in policies}
        assert by_sev["LOW"].mode == ResponseMode.ALERT_ONLY
        assert by_sev["MEDIUM"].mode == ResponseMode.ALERT_ONLY
        assert by_sev["HIGH"].mode == ResponseMode.APPROVAL_REQUIRED
        assert by_sev["CRITICAL"].mode == ResponseMode.AUTO

        admin_user = s.scalars(select(User).where(User.username == "admin")).first()
        assert admin_user is not None
        assert admin_user.role.name == "ADMIN"
        assert admin_user.hashed_password != "TestAdmin!123"
        assert verify_password(admin_user.hashed_password, "TestAdmin!123")
        assert not verify_password(admin_user.hashed_password, "wrong-password")


def test_seed_is_idempotent() -> None:
    _reset_schema()
    first = run_seed()
    second = run_seed()

    assert first["roles_created"] == 3
    assert second["roles_created"] == 0
    assert second["permissions_created"] == 0
    assert second["settings_created"] == 0
    assert second["response_policies_created"] == 0
    assert second["admin_created"] is False

    with session_scope() as s:
        assert s.scalar(select(func.count(Role.id))) == 3
        assert s.scalar(select(func.count(User.id))) == 1
        assert s.scalar(select(func.count(ResponsePolicy.id))) == 4


def test_password_hashing_security() -> None:
    h = hash_password("S0me!Passw0rd")
    assert "S0me!Passw0rd" not in h
    assert h.startswith("$argon2")
    assert verify_password(h, "S0me!Passw0rd")
    assert not verify_password(h, "S0me!Passw0rd!")
