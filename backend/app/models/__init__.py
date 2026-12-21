"""ORM model registry.

Importing this package registers every model on `Base.metadata`, which is what
Alembic autogeneration and `Base.metadata.create_all()` use.
"""

from app.models.alert import Alert
from app.models.audit import AuditLog
from app.models.cloud import CloudMetric, CloudResource
from app.models.cti import CtiEnrichment, CtiIndicator
from app.models.explanation import ShapExplanation
from app.models.incident import Incident
from app.models.ml import ModelMetric, ModelVersion, Prediction
from app.models.soar import ResponsePolicy, SoarAction, SoarPlaybook
from app.models.system import SystemSetting
from app.models.telemetry import NetworkEvent
from app.models.user import Permission, Role, User, role_permissions

__all__ = [
    "Alert",
    "AuditLog",
    "CloudMetric",
    "CloudResource",
    "CtiEnrichment",
    "CtiIndicator",
    "Incident",
    "ModelMetric",
    "ModelVersion",
    "NetworkEvent",
    "Permission",
    "Prediction",
    "ResponsePolicy",
    "Role",
    "ShapExplanation",
    "SoarAction",
    "SoarPlaybook",
    "SystemSetting",
    "User",
    "role_permissions",
]
