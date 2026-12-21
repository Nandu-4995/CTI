"""ORM model chain test: event -> prediction -> explanation -> alert -> incident."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select

from app.core.enums import (
    AlertStatus,
    FeedbackLabel,
    IncidentStatus,
    ModelAlgorithm,
    ModelStatus,
    ResponseMode,
    SeverityLevel,
    SoarActionStatus,
)
from app.models import (
    Alert,
    AuditLog,
    CloudMetric,
    CloudResource,
    CtiIndicator,
    Incident,
    ModelMetric,
    ModelVersion,
    NetworkEvent,
    Prediction,
    ResponsePolicy,
    Role,
    ShapExplanation,
    SoarAction,
    SoarPlaybook,
    SystemSetting,
    User,
)
from app.core.security import hash_password


def _make_role_user(session) -> tuple[Role, User]:
    role = Role(name="SECURITY_ANALYST", description="test role")
    user = User(
        username="analyst1",
        email="analyst1@example.com",
        hashed_password=hash_password("Analyst!123"),
        role=role,
    )
    session.add_all([role, user])
    session.flush()
    return role, user


def test_full_detection_chain(db_session) -> None:
    _, user = _make_role_user(db_session)

    event = NetworkEvent(
        event_uid="e" + "1" * 63,
        timestamp=datetime.now(timezone.utc),
        source_ip="203.0.113.7",
        destination_ip="10.0.0.5",
        source_port=44444,
        destination_port=22,
        protocol="TCP",
        telemetry_type="synthetic",
        flow_duration=1.5,
        packet_count=1200,
        byte_count=900_000,
        packet_rate=800.0,
        byte_rate=600_000.0,
        features={"packet_rate": 800.0, "flow_duration": 1.5},
        raw_record={"note": "synthetic test event"},
    )
    db_session.add(event)
    db_session.flush()

    model = ModelVersion(
        name="xgboost-ids",
        version="1.0.0",
        algorithm=ModelAlgorithm.XGBOOST,
        task_type="multiclass",
        dataset_name="CIC-IDS2017",
        status=ModelStatus.ACTIVE,
        feature_list=["packet_rate", "flow_duration"],
        hyperparameters={"n_estimators": 200},
        artifact_path="models/xgboost-ids-1.0.0.joblib",
        trained_by=user.id,
    )
    db_session.add(model)
    db_session.flush()

    db_session.add(
        ModelMetric(
            model_version_id=model.id, metric_name="f1", split="test",
            value=0.97, class_name="DDoS",
        )
    )

    prediction = Prediction(
        network_event_id=event.id,
        model_version_id=model.id,
        predicted_class="DDoS",
        is_malicious=True,
        confidence=0.97,
        risk_score=91,
        severity=SeverityLevel.CRITICAL,
        explanation_generated=True,
    )
    db_session.add(prediction)
    db_session.flush()

    explanation = ShapExplanation(
        prediction_id=prediction.id,
        method="tree_explainer",
        base_value=-1.2,
        output_value=2.4,
        top_features=[
            {"feature": "packet_rate", "feature_value": 800.0,
             "shap_value": 0.42, "direction": "positive"},
        ],
    )
    db_session.add(explanation)

    incident = Incident(
        incident_code="INC-2026-000001",
        title="SSH brute force from 203.0.113.7",
        severity=SeverityLevel.CRITICAL,
        status=IncidentStatus.NEW,
        attack_type="Brute Force",
        source_ip="203.0.113.7",
        risk_score=91,
        created_by=user.id,
        analyst_notes=[],
    )
    db_session.add(incident)
    db_session.flush()

    alert = Alert(
        title="DDoS from 203.0.113.7",
        severity=SeverityLevel.CRITICAL,
        attack_type="DDoS",
        source_ip="203.0.113.7",
        destination_ip="10.0.0.5",
        risk_score=91,
        confidence=0.97,
        status=AlertStatus.NEW,
        feedback=FeedbackLabel.UNREVIEWED,
        prediction_id=prediction.id,
        network_event_id=event.id,
        incident_id=incident.id,
        acknowledged_by=user.id,
        acknowledged_at=datetime.now(timezone.utc),
        correlation_key="src:203.0.113.7|DDoS",
    )
    db_session.add(alert)
    db_session.flush()

    playbook = SoarPlaybook(
        name="critical-severity",
        description="Block critical threats",
        min_risk=80,
        require_malicious_cti=True,
        steps=[{"type": "BLOCK_IP", "params": {"duration_minutes": 30}}],
        created_by=user.id,
    )
    action = SoarAction(
        playbook=playbook,
        alert=alert,
        incident=incident,
        action_type="BLOCK_IP",
        parameters={"ip": "203.0.113.7", "duration_minutes": 30},
        status=SoarActionStatus.SIMULATED,
        dry_run=True,
        executed_by="system",
    )
    db_session.add_all([playbook, action])
    db_session.flush()

    db_session.add(
        CtiIndicator(
            indicator="203.0.113.7",
            indicator_type="IP",
            reputation="MALICIOUS",
            confidence=0.9,
            source="local",
            tags=["bruteforce", "ssh"],
        )
    )
    db_session.add(
        CloudResource(
            resource_type="EC2",
            external_id="i-0abc123",
            name="web-1",
            status="running",
            region="us-east-1",
        )
    )
    db_session.flush()
    cloud_resource = db_session.scalars(
        select(CloudResource).where(CloudResource.external_id == "i-0abc123")
    ).one()
    db_session.add(
        CloudMetric(
            resource=cloud_resource,
            metric_name="CPUUtilization",
            value=42.5,
            unit="Percent",
        )
    )
    db_session.add(AuditLog(actor="system", action="ip.block", resource="ip",
                            resource_id="203.0.113.7", details={"dry_run": True}))
    db_session.add(SystemSetting(key="demo.key", value={"a": 1}, description="t"))
    db_session.commit()

    # ---- verify the relationships resolve correctly ----
    loaded_alert = db_session.scalars(
        select(Alert).where(Alert.id == alert.id)
    ).one()
    assert loaded_alert.prediction.predicted_class == "DDoS"
    assert loaded_alert.prediction.explanation.top_features[0]["feature"] == "packet_rate"
    assert loaded_alert.incident.incident_code == "INC-2026-000001"
    assert loaded_alert.network_event.source_ip == "203.0.113.7"
    assert loaded_alert.acknowledged_by_user.username == "analyst1"

    loaded_incident = db_session.scalars(
        select(Incident).where(Incident.id == incident.id)
    ).one()
    assert len(loaded_incident.alerts) == 1
    assert loaded_incident.soar_actions[0].status == SoarActionStatus.SIMULATED

    loaded_model = db_session.scalars(
        select(ModelVersion).where(ModelVersion.id == model.id)
    ).one()
    assert loaded_model.metrics[0].metric_name == "f1"
    assert loaded_model.trained_by_user.username == "analyst1"


def test_enum_roundtrip_and_unique_constraints(db_session) -> None:
    _, user = _make_role_user(db_session)
    policy = ResponsePolicy(
        name="custom-high",
        severity=SeverityLevel.HIGH,
        min_risk=60,
        max_risk=79,
        mode=ResponseMode.APPROVAL_REQUIRED,
        updated_by=user.username,
    )
    db_session.add(policy)
    db_session.commit()

    loaded = db_session.scalars(
        select(ResponsePolicy).where(ResponsePolicy.name == "custom-high")
    ).one()
    assert loaded.mode == ResponseMode.APPROVAL_REQUIRED
    assert loaded.severity == SeverityLevel.HIGH

    # Unique constraint on users.username must reject duplicates.
    import sqlalchemy.exc as sa_exc

    dup = User(
        username="analyst1",
        email="other@example.com",
        hashed_password=hash_password("X"),
        role_id=user.role_id,
    )
    db_session.add(dup)
    try:
        db_session.commit()
    except sa_exc.IntegrityError:
        db_session.rollback()
    else:  # pragma: no cover
        raise AssertionError("expected IntegrityError for duplicate username")
