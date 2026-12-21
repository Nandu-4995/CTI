# Database Design

PostgreSQL is the production database; tests run the identical schema on
SQLite. Enums are implemented as `VARCHAR + CHECK`-compatible portable types
(`native_enum=False`) so migrations behave identically on both engines.

Migration: `backend/alembic/versions/6986a3487e5a_initial_schema.py`
(20 domain tables + `alembic_version`).

---

## Entity relationship overview

```text
roles 1──∞ role_permissions ∞──1 permissions
  │
  │ 1
  ∞
users ────────────────┐
  │                   │
  │ creates/trains    │ owns/assigns
  ▼                   ▼
model_versions      incidents 1──∞ alerts ∞──1 predictions
  │ 1                    │            │            │ 1
  │                      │            │            ▼
  ∞                      │            │      shap_explanations
model_metrics             │            │
                          │            └──∞ soar_actions ∞──1 soar_playbooks
                          │            └──∞ cti_enrichments
                          │
network_events 1──∞ predictions
       │
       └──∞ alerts

cti_indicators (standalone local intel store)
response_policies (per-severity gate)
cloud_resources 1──∞ cloud_metrics
system_settings (key/value runtime config)
audit_logs (append-only)
```

---

## Tables

### Identity & RBAC

| Table | Purpose | Key columns |
|---|---|---|
| `users` | Accounts | `username` UQ, `email` UQ, `hashed_password` (Argon2id), `role_id` FK→roles, `is_active`, `last_login_at` |
| `roles` | Named roles | `name` UQ (`ADMIN` / `SECURITY_ANALYST` / `VIEWER`) |
| `permissions` | Granular rights | `code` UQ (`alerts.acknowledge`, `models.manage`, …) |
| `role_permissions` | M2M grant | PK(`role_id`,`permission_id`), CASCADE |

### Detection pipeline

| Table | Purpose | Key columns |
|---|---|---|
| `network_events` | Normalized telemetry | `event_uid` UQ, `timestamp`↓, `source_ip`↓, `destination_ip`↓, ports, `protocol`, `telemetry_type`, flow scalars (duration/packets/bytes/rates), `features` JSON, `raw_record` JSON |
| `model_versions` | Versioned artifacts | (`name`,`version`) UQ, `algorithm`, `task_type`, `status`↓, `feature_list` JSON, `hyperparameters` JSON, `artifact_path`, `trained_by` FK |
| `model_metrics` | Evaluation results | `model_version_id` FK CASCADE, `metric_name`, `class_name`, `split`, `value` |
| `predictions` | One inference result | `network_event_id` FK CASCADE, `model_version_id` FK RESTRICT, `predicted_class`↓, `is_malicious`, `confidence`, `risk_score`, `severity`, `explanation_generated` |
| `shap_explanations` | XAI output | `prediction_id` FK UQ CASCADE, `method`, `base_value`, `output_value`, `top_features` JSON, `error` |

### Case management

| Table | Purpose | Key columns |
|---|---|---|
| `alerts` | Analyst-facing detection | `severity`↓, `attack_type`↓, `source_ip`↓, `risk_score`, `status`↓, `feedback`↓, `correlation_key`↓, FKs to prediction/event/incident (SET NULL), ack + feedback users/times, `context` JSON |
| `incidents` | Correlated cases | `incident_code` UQ (`INC-YYYY-NNNNNN`), `status`↓, `severity`↓, `attack_type`, `risk_score`, `analyst_notes` JSON, `assigned_to`, `closed_at` |

### Threat intelligence

| Table | Purpose | Key columns |
|---|---|---|
| `cti_indicators` | Local indicator DB | (`indicator`,`indicator_type`,`source`) UQ, `reputation`, `confidence`, `first_seen`/`last_seen`, `tags` JSON |
| `cti_enrichments` | Provider results | `provider`, `status`↓, `reputation`, `result` JSON, `duration_ms`, `fetched_at`↓, FK alert/incident |

### SOAR

| Table | Purpose | Key columns |
|---|---|---|
| `soar_playbooks` | Declarative playbooks | `name` UQ, risk/severity band, `min_confidence`, `require_malicious_cti`, `steps` JSON, `enabled`, `priority` |
| `soar_actions` | Executed steps (audit) | `action_type`↓, `status`↓, `dry_run`, `parameters`/`result` JSON, `executed_by`, timestamps |
| `response_policies` | Human-in-the-loop gates | `severity` UQ, `min_risk`/`max_risk`, `mode` (AUTO/APPROVAL_REQUIRED/ALERT_ONLY), `max_block_minutes` |

### Cloud & platform

| Table | Purpose | Key columns |
|---|---|---|
| `cloud_resources` | Inventory | (`resource_type`,`external_id`,`region`) UQ, `status`, `details` JSON |
| `cloud_metrics` | Time series | `metric_name`↓, `value`, `unit`, `recorded_at`↓ |
| `system_settings` | Runtime config | PK `key`, `value` JSON, `updated_by`, `updated_at` |
| `audit_logs` | Append-only trail | `actor`↓, `action`↓, `result`, `ip_address`, `details` JSON, `created_at`↓ |

---

## Indexing strategy

Every column used in dashboard filters or pipeline lookups is indexed:
`timestamp`, `source_ip`, `destination_ip`, `severity`, `status`,
`attack_type`, `incident_id`, `predicted_class`, `created_at`.

Composite indexes for the hot queries:

- `ix_network_events_src_ts (source_ip, timestamp)` — top talkers / history
- `ix_network_events_dst_ts (destination_ip, timestamp)` — asset-centric views

Plus unique constraints (`event_uid`, `incident_code`, `prediction_id` on
alerts, indicator+type+source, …) that prevent duplicate pipeline artifacts.

## Delete / retention semantics

- Telemetry purge cascades to `predictions` → `shap_explanations` (raw evidence).
- `alerts` keep denormalized snapshots and survive artifact purge (`SET NULL`).
- `audit_logs` are never deleted by application code paths.
- Role/user deletion is restricted (`RESTRICT`) or nulled (`SET NULL`) as
  appropriate so historical records remain attributable.

## Seed data (idempotent — `python -m app.db.seed`)

1. 3 roles + 21 permission codes
2. 12 `system_settings` defaults (risk weights, thresholds, dry-run…)
3. 4 `response_policies` (LOW/MEDIUM→ALERT_ONLY, HIGH→APPROVAL_REQUIRED, CRITICAL→AUTO)
4. Bootstrap admin (only when `BOOTSTRAP_ADMIN_PASSWORD` is set)
