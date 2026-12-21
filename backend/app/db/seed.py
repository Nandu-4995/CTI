"""Idempotent database seed.

Creates reference data on first start (safe to run repeatedly):
  1. Roles + permissions (RBAC)
  2. System settings (safe defaults)
  3. Response policies (human-in-the-loop gates per severity)
  4. Bootstrap admin user (only when BOOTSTRAP_ADMIN_PASSWORD is set)

CLI:  python -m app.db.seed
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import ResponseMode, SeverityLevel, UserRole
from app.core.security import hash_password
from app.db.session import session_scope
from app.models import (
    Permission,
    ResponsePolicy,
    Role,
    SystemSetting,
    User,
)

logger = logging.getLogger("app.seed")

# ---------------------------------------------------------------------------
# Permission catalog
# ---------------------------------------------------------------------------
ALL_PERMISSIONS: list[tuple[str, str]] = [
    ("dashboard.view", "View the SOC dashboard"),
    ("alerts.view", "View alerts"),
    ("alerts.acknowledge", "Acknowledge / triage alerts"),
    ("alerts.feedback", "Submit true/false positive feedback"),
    ("incidents.view", "View incidents"),
    ("incidents.manage", "Update incident lifecycle and notes"),
    ("explanations.view", "View SHAP explanations"),
    ("cti.view", "View threat intelligence lookups"),
    ("cti.manage", "Manage local CTI indicators"),
    ("models.view", "View ML models and metrics"),
    ("models.manage", "Train / activate / archive models"),
    ("playbooks.view", "View SOAR playbooks"),
    ("playbooks.execute", "Execute authorized playbooks"),
    ("playbooks.manage", "Create / edit playbooks"),
    ("cloud.view", "View cloud resources and metrics"),
    ("cloud.manage", "Trigger cloud actions (scaling, security groups)"),
    ("audit.view", "View audit logs"),
    ("users.manage", "Manage user accounts"),
    ("settings.manage", "Modify system settings"),
    ("policies.manage", "Modify response policies"),
    ("reports.view", "Export incident reports"),
]

ROLE_PERMISSIONS: dict[str, list[str]] = {
    UserRole.ADMIN.value: [code for code, _ in ALL_PERMISSIONS],
    UserRole.SECURITY_ANALYST.value: [
        "dashboard.view",
        "alerts.view",
        "alerts.acknowledge",
        "alerts.feedback",
        "incidents.view",
        "incidents.manage",
        "explanations.view",
        "cti.view",
        "models.view",
        "playbooks.view",
        "playbooks.execute",
        "cloud.view",
        "audit.view",
        "reports.view",
    ],
    UserRole.VIEWER.value: [
        "dashboard.view",
        "alerts.view",
        "incidents.view",
        "reports.view",
    ],
}

ROLE_DESCRIPTIONS = {
    UserRole.ADMIN.value: "Full platform administration",
    UserRole.SECURITY_ANALYST.value: "Investigate alerts and run response playbooks",
    UserRole.VIEWER.value: "Read-only dashboard access",
}

# ---------------------------------------------------------------------------
# System settings defaults (value, description)
# ---------------------------------------------------------------------------
DEFAULT_SETTINGS: dict[str, tuple[Any, str]] = {
    "ml_confidence_threshold": (0.75, "Minimum ML confidence before auto-response"),
    "risk_weights": (
        {
            "ml": 0.40,
            "cti": 0.25,
            "behavioral": 0.15,
            "frequency": 0.10,
            "asset_criticality": 0.10,
        },
        "Weights used by the risk scoring engine (must sum to 1.0)",
    ),
    "severity_thresholds": (
        {"low_max": 29, "medium_max": 59, "high_max": 79},
        "Risk score band upper bounds (0-100)",
    ),
    "dry_run_mode": (True, "When true, response actions are SIMULATED only"),
    "auto_response_enabled": (False, "Master switch for automated SOAR execution"),
    "block_duration_minutes": (30, "Default duration for temporary IP blocks"),
    "correlation_window_seconds": (30, "Time window for alert correlation"),
    "correlation_max_events": (100, "Max events folded into one correlated alert"),
    "alert_retention_days": (90, "Retention period for alerts/events"),
    "cti_cache_ttl_seconds": (3600, "TTL for cached CTI enrichment results"),
    "aws_scaling": (
        {
            "max_capacity": 4,
            "scale_out_cpu_threshold": 70,
            "scale_in_cpu_threshold": 30,
            "cooldown_seconds": 300,
        },
        "Auto-scaling guardrails (cost safety)",
    ),
    "notification_channels": (
        {"dashboard": True, "email": False, "webhook": False},
        "Enabled notification channels",
    ),
}

# ---------------------------------------------------------------------------
# Response policies (Section 23 of the specification)
# ---------------------------------------------------------------------------
DEFAULT_RESPONSE_POLICIES: list[dict[str, Any]] = [
    {
        "name": "low-severity",
        "severity": SeverityLevel.LOW,
        "min_risk": 0,
        "max_risk": 29,
        "mode": ResponseMode.ALERT_ONLY,
        "max_block_minutes": 0,
    },
    {
        "name": "medium-severity",
        "severity": SeverityLevel.MEDIUM,
        "min_risk": 30,
        "max_risk": 59,
        "mode": ResponseMode.ALERT_ONLY,
        "max_block_minutes": 0,
    },
    {
        "name": "high-severity",
        "severity": SeverityLevel.HIGH,
        "min_risk": 60,
        "max_risk": 79,
        "mode": ResponseMode.APPROVAL_REQUIRED,
        "max_block_minutes": 30,
    },
    {
        "name": "critical-severity",
        "severity": SeverityLevel.CRITICAL,
        "min_risk": 80,
        "max_risk": 100,
        "mode": ResponseMode.AUTO,
        "max_block_minutes": 60,
    },
]


def seed_roles_and_permissions(session: Session) -> dict[str, int]:
    created = {"roles": 0, "permissions": 0}
    existing_perms = {
        p.code for p in session.scalars(select(Permission)).all()
    }
    for code, description in ALL_PERMISSIONS:
        if code not in existing_perms:
            session.add(Permission(code=code, description=description))
            created["permissions"] += 1
    session.flush()

    perm_by_code = {
        p.code: p for p in session.scalars(select(Permission)).all()
    }
    existing_roles = {r.name for r in session.scalars(select(Role)).all()}
    for role_name, codes in ROLE_PERMISSIONS.items():
        if role_name in existing_roles:
            continue
        role = Role(
            name=role_name,
            description=ROLE_DESCRIPTIONS.get(role_name),
            permissions=[perm_by_code[c] for c in codes if c in perm_by_code],
        )
        session.add(role)
        created["roles"] += 1
    # NOTE: sessions run with autoflush=False, so flush explicitly before
    # later seed steps query for these rows.
    session.flush()
    return created


def seed_system_settings(session: Session, actor: str = "system") -> int:
    created = 0
    for key, (value, description) in DEFAULT_SETTINGS.items():
        existing = session.get(SystemSetting, key)
        if existing is None:
            session.add(SystemSetting(key=key, value=value, description=description,
                                      updated_by=actor))
            created += 1
    return created


def seed_response_policies(session: Session, actor: str = "system") -> int:
    created = 0
    existing = {
        p.name for p in session.scalars(select(ResponsePolicy)).all()
    }
    for spec in DEFAULT_RESPONSE_POLICIES:
        if spec["name"] in existing:
            continue
        session.add(ResponsePolicy(**{**spec, "enabled": True, "updated_by": actor}))
        created += 1
    return created


def seed_admin_user(session: Session) -> bool:
    """Create the bootstrap admin if configured and not already present."""
    settings = get_settings()
    password = settings.bootstrap_admin_password
    if not password:
        logger.warning(
            "BOOTSTRAP_ADMIN_PASSWORD is not set — skipping admin user creation"
        )
        return False
    username = settings.bootstrap_admin_username
    if session.scalars(select(User).where(User.username == username)).first():
        return False

    role = session.scalars(
        select(Role).where(Role.name == UserRole.ADMIN.value)
    ).first()
    if role is None:  # pragma: no cover — roles are seeded first
        raise RuntimeError("ADMIN role missing — seed roles before admin user")

    session.add(
        User(
            username=username,
            email=settings.bootstrap_admin_email,
            hashed_password=hash_password(password),
            role_id=role.id,
            is_active=True,
        )
    )
    logger.warning(
        "Bootstrap admin '%s' created — change the default password immediately "
        "in any non-local deployment", username,
    )
    return True


def run_seed() -> dict[str, Any]:
    """Run all seed steps inside one transaction. Returns a summary dict."""
    with session_scope() as session:
        counts = seed_roles_and_permissions(session)
        settings_created = seed_system_settings(session)
        policies_created = seed_response_policies(session)
        admin_created = seed_admin_user(session)
        summary = {
            "roles_created": counts["roles"],
            "permissions_created": counts["permissions"],
            "settings_created": settings_created,
            "response_policies_created": policies_created,
            "admin_created": admin_created,
        }
    logger.info("Seed complete: %s", summary)
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(run_seed())
