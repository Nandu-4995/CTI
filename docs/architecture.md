# System Architecture

**AI-Driven Cyber Threat Intelligence Platform with SOAR, Explainable AI, and Cloud Auto-Scaling**

This document describes the proposed architecture, the major components, and
the end-to-end data flow. It is the reference for all development phases.

---

## 1. Design goals

| Goal | How the architecture supports it |
|---|---|
| Correctness | Typed schemas (Pydantic) end-to-end, portable DB constraints, tests at every layer |
| Security | RBAC + Argon2, dry-run-by-default SOAR, append-only audit, secrets only via env |
| Maintainability | Modular pipeline stages, one responsibility per package, Alembic migrations |
| Explainability | SHAP explanations stored per prediction, surfaced in API + dashboard |
| Performance | Async FastAPI, indexed queries, background-safe SHAP, WS instead of polling |
| Availability | Cloud-aware scaling with guardrails; graceful degradation when a subsystem fails |

---

## 2. High-level component diagram

```text
                 INTERNET / NETWORK
                        |
                        v
              +--------------------+
              | Zeek / Scapy       |   (or synthetic event generator)
              | Network Telemetry  |
              +---------+----------+
                        |
                        v
              +--------------------+
              | Feature Extraction |   zeek/ parsers + app/services/features
              +---------+----------+
                        |
                        v
              +--------------------+
              | ML Detection       |   XGBoost (primary) + Random Forest
              | RF + XGBoost       |   model registry / versioning
              +---------+----------+
                        |
           +------------+------------+
           |                         |
           v                         v
   +---------------+         +---------------+
   | SHAP / XAI    |         | CTI Enrichment|
   | TreeExplainer |         | provider layer|
   +-------+-------+         +-------+-------+
           |                         |
           +------------+------------+
                        |
                        v
              +--------------------+
              | Alert Correlation  |   time-window grouping
              | & Risk Engine      |   0-100 configurable weights
              +---------+----------+
                        |
                        v
              +--------------------+
              | SOAR Engine        |   playbooks + response policies
              | Playbook Manager   |   dry-run / approval / auto
              +---------+----------+
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
     Rate Limit     Block IP     AWS Security
     (local)        (local)      Group / Scaling
          |             |             |
          +-------------+-------------+
                        |
                        v
              +--------------------+
              | Audit + Database   |   PostgreSQL (append-only audit)
              +---------+----------+
                        |
                        v
              +--------------------+
              | FastAPI Backend    |   REST + WebSocket + OpenAPI
              +---------+----------+
                        |
                        v
              +--------------------+
              | React SOC          |   dark dashboard, real-time
              | Dashboard          |
              +--------------------+

                        AWS
                         |
           +-------------+-------------+
           |                           |
           v                           v
    CloudWatch Metrics          Auto Scaling Group
    EC2 / Security Groups       (guarded, bounded)
```

---

## 3. End-to-end data flow

```text
Telemetry
   ↓
Parser (Zeek log / Scapy / synthetic)
   ↓
Validation (Pydantic schema, IP/port sanity, dedup by event_uid)
   ↓
Feature Extraction (flow features → NetworkEvent.features)
   ↓
Normalization (same feature order as model.feature_list)
   ↓
ML Prediction (XGBoost primary, RF comparison) → Prediction row
   ↓
Risk Scoring (ML + CTI + behavioral + frequency + asset criticality → 0-100)
   ↓
CTI Enrichment (local DB first, providers behind interface, cached, timeout-safe)
   ↓
SHAP Explanation (TreeExplainer → ShapExplanation.top_features)
   ↓
Correlation (same src/attack within window → one Alert, not 100)
   ↓
Alert Generation (severity, status workflow, WebSocket push)
   ↓
SOAR Decision (response policy gate: AUTO / APPROVAL / ALERT_ONLY)
   ↓
Response (playbook steps via fixed action registry; dry-run = SIMULATED)
   ↓
Audit Log (actor, action, resource, result — append-only)
   ↓
Dashboard (REST queries + WebSocket live feed)
   ↓
Cloud Monitor → Guarded Auto-Scaling (legit surge vs attack distinguished)
```

Every stage is a separate module under `backend/app/` — no stage may import
"upward" (e.g. the ML layer never imports FastAPI).

---

## 4. Backend package layout

```
backend/app/
├── api/            # FastAPI routers (v1), dependencies
├── core/           # config, logging, security, exceptions, enums
├── db/             # base, session, mixins, seed
├── models/         # SQLAlchemy ORM models (one file per domain)
├── schemas/        # Pydantic request/response models
├── services/       # business logic (risk, correlation, audit facade)
├── ml/             # prediction engine, model registry, loaders
├── cti/            # provider abstraction + local/provider implementations
├── soar/           # playbook engine, action registry, policies
├── cloud/          # CloudSecurityProvider abstraction + AWS + simulation
├── telemetry/      # Zeek parsers, Scapy ingestion, feature extraction
└── websocket/      # ConnectionManager + broadcast channels
```

### Dependency rule

```
api → services → (ml | cti | soar | cloud | telemetry) → models → db → core
```

`core` imports nothing from the application itself.

---

## 5. Major components

### 5.1 Telemetry ingestion (Phase 5)
- **Zeek**: parser for `conn.log`, `dns.log`, `http.log`, `ssl.log`, `ssh.log`
  (TSV + JSON output both handled; new log types are pluggable).
- **Scapy**: packet-summary extraction — metadata only, never full payloads.
- **Synthetic generator**: safe attack-class traffic for demos; enters the
  exact same pipeline as real telemetry.

### 5.2 ML detection (Phase 3)
- **XGBoost** = primary model, **Random Forest** = comparison model.
- Model registry: `model_versions` (immutable artifacts), `model_metrics`
  (per-class, per-split), activate/rollback semantics — production model is
  never overwritten in place.
- Training pipeline: load → validate → clean → dedup → encode → select
  features → stratified split → imbalance handling → train → evaluate →
  serialize → store metadata. Test set is never touched during training.

### 5.3 Explainability (Phase 4)
- TreeSHAP (`shap.TreeExplainer`) matches both RF and XGBoost.
- Stored per prediction: base value, output value, top-N feature contributions
  with direction. SHAP failure degrades gracefully (`error` column) and never
  breaks detection.
- Explanations are computed asynchronously under load, on demand for the
  alert-details page, or eagerly for low-volume/high-severity events.

### 5.4 CTI enrichment (Phase 6)
```
CTIProvider (interface)
   ├── LocalThreatDatabase   (always available — offline fallback)
   ├── AbuseIPDBProvider     (example external, optional API key)
   └── OTXProvider           (example external, optional API key)
```
- Timeout + retry + cache (`cti_enrichments`, TTL via settings).
- A provider outage marks enrichment `TIMEOUT/ERROR` — the detection pipeline
  continues; alerts are still created (context notes CTI unavailable).

### 5.5 Risk scoring (Phase 7)
```
risk = 100 × ( w_ml·ml + w_cti·cti + w_behavioral·beh + w_freq·freq + w_asset·asset )
```
Weights and severity bands are configuration (`system_settings` + env), so
analysts can tune without deploys. Bands: `LOW ≤29, MEDIUM ≤59, HIGH ≤79,
CRITICAL ≥80`.

### 5.6 Correlation & incidents (Phase 7)
- Events sharing `(source_ip, attack_type)` inside a sliding window collapse
  into **one** alert (`correlation_key`), capping alert volume.
- Incident lifecycle: `NEW → INVESTIGATING → CONTAINED → RESOLVED → CLOSED`
  with analyst notes, assignment, and related alerts.

### 5.7 SOAR engine (Phase 8)
- Playbooks are **declarative JSON** (conditions + ordered steps), executed by
  a **fixed action registry** (`CREATE_ALERT`, `RATE_LIMIT`, `BLOCK_IP`,
  `AWS_SECURITY_GROUP`, `SCALE_OUT`, `NOTIFY`, …). Free-form shell input is
  rejected by design (Rule 6).
- **Response policies** gate execution per severity:
  `ALERT_ONLY` (low/medium) · `APPROVAL_REQUIRED` (high) · `AUTO` (critical
  *and* high confidence *and* malicious CTI).
- **Dry-run mode (default ON)** records actions as `SIMULATED` — safe for
  demos and protects real infrastructure.
- Every execution writes `soar_actions` + `audit_logs`.

### 5.8 Cloud layer (Phase 9)
```
CloudSecurityProvider (interface)
   ├── AWSCloudSecurityProvider   (boto3: CloudWatch, EC2, ASG, SG rules)
   └── SimulatedCloudProvider     (local metrics + recorded scaling actions)
```
- Scaling guardrails: max capacity, cooldown, CPU/network thresholds, and an
  **attack-aware gate** — when malicious traffic is being mitigated, scale-out
  is capped and paired with mitigation instead of blind scale-out.
- No AWS resource is ever created unless explicitly configured
  (`AWS_ENABLED=true` + credentials); the simulator is the default.

### 5.9 Frontend (Phase 10)
- React + Tailwind dark SOC theme, React Router pages
  (`/dashboard`, `/alerts/:id`, `/incidents/:id`, `/threat-intelligence`,
  `/models`, `/playbooks`, `/cloud`, `/audit-logs`, `/settings`, `/users`).
- Axios for REST, native WebSocket for live events, Recharts for timelines /
  distributions. All numbers come from backend queries — never hardcoded.

---

## 6. Cross-cutting concerns

| Concern | Mechanism |
|---|---|
| AuthN/AuthZ | JWT (access+refresh), Argon2id hashes, RBAC roles × permission codes |
| Audit | `audit_logs` append-only; every config change, response action, login |
| Validation | Pydantic at API boundary; typed ORM columns; port/IP sanity checks |
| Errors | Consistent `{"detail", "code"}` envelope; graceful degradation per subsystem |
| Observability | Structured logs (text/json), request IDs, `/health`, `/health/db` |
| Real-time | WebSocket channels (`events`, `alerts`, `cloud`) with dead-socket pruning |
| Secrets | `.env` only (git-never), compose `${VAR:-safe-default}` for local dev |
| Data retention | Configurable `alert_retention_days`; soft FKs (`SET NULL`) keep audits intact |

---

## 7. Deployment modes

**Mode 1 — Local (default, no cloud account):**
`docker compose up --build` → PostgreSQL + backend + frontend (+ optional
Zeek), synthetic telemetry, dry-run responses, simulated cloud metrics.

**Mode 2 — AWS:**
Same containers on EC2/ECS, RDS PostgreSQL, CloudWatch + ASG integration,
real security-group actions gated by response policies.
See `deployment/aws/README.md` and `docs/deployment.md` (Phase 13).

---

## 8. Phase map

| Phase | Delivers | Key artifacts |
|---|---|---|
| **1 (this phase)** | Architecture, repo, Docker, schema, config, dev env | compose, models, alembic, tests, docs |
| 2 | AuthN/Z, RBAC, audit API | JWT endpoints, permissions deps |
| 3 | ML pipeline RF+XGBoost, registry | training code, prediction engine |
| 4 | SHAP explainability | explanation service + API |
| 5 | Telemetry (Zeek/Scapy) + features | parsers, pipeline workers |
| 6 | CTI providers + local DB | enrichment service, cache |
| 7 | Risk, correlation, alerts, incidents | risk engine, workflows |
| 8 | SOAR playbooks + policies | engine, dry-run, approvals |
| 9 | AWS integration + scaling | boto3 provider, guardrails |
| 10 | SOC dashboard (all pages) | React pages, WS live feed |
| 11 | Integration glue | demo scenario end-to-end |
| 12 | Testing (unit/integration/load) | coverage, ML eval reports |
| 13 | Deployment + docs | runbooks, AWS guide, README |

---

## 9. Key safety decisions (security-implications summary)

1. **Dry-run by default** — automated blocking can never surprise an operator;
   `DRY_RUN_MODE=false` is an explicit, audited choice.
2. **Auto-response off by default** — the platform alerts first; enabling
   automatic actions is a deliberate admin action.
3. **No shell execution** — SOAR actions map to a typed registry; there is no
   code path from user input to `subprocess`.
4. **CTI/AWS failures degrade, never crash** — detection continues with the
   enrichment flagged unavailable.
5. **Bootstrap credentials are dev-scoped** — seeded only when
   `BOOTSTRAP_ADMIN_PASSWORD` is set, logged loudly, documented for rotation.
