"""Configuration system tests."""

from __future__ import annotations

from app.core.config import Settings, get_settings


def test_settings_singleton() -> None:
    assert get_settings() is get_settings()


def test_safe_defaults_for_automation() -> None:
    """The platform must ship with dry-run ON and auto-response OFF."""
    s = get_settings()
    assert s.dry_run_mode is True
    assert s.auto_response_enabled is False
    assert s.aws_enabled is False


def test_cors_origin_parsing() -> None:
    s = Settings(cors_origins="http://a.example, http://b.example ,")
    assert s.cors_origin_list == ["http://a.example", "http://b.example"]


def test_severity_bands() -> None:
    s = get_settings()
    assert s.severity_for_score(0) == "LOW"
    assert s.severity_for_score(29) == "LOW"
    assert s.severity_for_score(30) == "MEDIUM"
    assert s.severity_for_score(59) == "MEDIUM"
    assert s.severity_for_score(60) == "HIGH"
    assert s.severity_for_score(79) == "HIGH"
    assert s.severity_for_score(80) == "CRITICAL"
    assert s.severity_for_score(100) == "CRITICAL"


def test_risk_weights_sum_validation() -> None:
    get_settings().validate_risk_weights()  # defaults must be valid
    bad = Settings(
        risk_weight_ml=0.9,
        risk_weight_cti=0.9,
        risk_weight_behavioral=0.0,
        risk_weight_frequency=0.0,
        risk_weight_asset_criticality=0.0,
    )
    try:
        bad.validate_risk_weights()
    except ValueError as exc:
        assert "sum to 1.0" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError for invalid weights")
