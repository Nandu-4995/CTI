"""Shared enumerations.

Attack-type labels are intentionally NOT enumerated: the valid classes depend
on the training dataset (CIC-IDS2017 vs CSE-CIC-IDS2018) and are stored as
validated strings. Everything that is genuinely fixed by the domain is an
Enum here so API schemas and the database stay consistent.
"""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    SECURITY_ANALYST = "SECURITY_ANALYST"
    VIEWER = "VIEWER"


class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertStatus(str, Enum):
    NEW = "NEW"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class IncidentStatus(str, Enum):
    NEW = "NEW"
    INVESTIGATING = "INVESTIGATING"
    CONTAINED = "CONTAINED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class FeedbackLabel(str, Enum):
    UNREVIEWED = "UNREVIEWED"
    TRUE_POSITIVE = "TRUE_POSITIVE"
    FALSE_POSITIVE = "FALSE_POSITIVE"
    BENIGN = "BENIGN"


class ModelAlgorithm(str, Enum):
    RANDOM_FOREST = "RANDOM_FOREST"
    XGBOOST = "XGBOOST"


class ModelStatus(str, Enum):
    TRAINING = "TRAINING"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    ARCHIVED = "ARCHIVED"
    FAILED = "FAILED"


class IndicatorType(str, Enum):
    IP = "IP"
    DOMAIN = "DOMAIN"
    URL = "URL"
    HASH = "HASH"


class IndicatorReputation(str, Enum):
    MALICIOUS = "MALICIOUS"
    SUSPICIOUS = "SUSPICIOUS"
    NEUTRAL = "NEUTRAL"
    BENIGN = "BENIGN"
    UNKNOWN = "UNKNOWN"


class CtiEnrichmentStatus(str, Enum):
    SUCCESS = "SUCCESS"
    NOT_FOUND = "NOT_FOUND"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"
    DISABLED = "DISABLED"
    CACHE_HIT = "CACHE_HIT"


class ResponseMode(str, Enum):
    AUTO = "AUTO"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    ALERT_ONLY = "ALERT_ONLY"


class SoarActionStatus(str, Enum):
    PENDING = "PENDING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    SIMULATED = "SIMULATED"
    DENIED = "DENIED"


class CloudResourceType(str, Enum):
    EC2 = "EC2"
    AUTO_SCALING_GROUP = "AUTO_SCALING_GROUP"
    SECURITY_GROUP = "SECURITY_GROUP"
    LOAD_BALANCER = "LOAD_BALANCER"
    RDS = "RDS"
    OTHER = "OTHER"


class AuditResult(str, Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    DENIED = "DENIED"
