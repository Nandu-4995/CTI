# 🛡️ AI-Driven Cyber Threat Intelligence Platform

**with SOAR, Explainable AI, and Cloud Auto-Scaling**

A production-oriented Security Operations Center platform that detects,
classifies, explains, enriches, correlates, and responds to network threats —
combining **Machine Learning (XGBoost + Random Forest)**, **SHAP Explainable
AI**, **Cyber Threat Intelligence**, a **custom SOAR engine**, **AWS cloud
auto-scaling**, and a **real-time SOC dashboard** into one system.

```text
DETECT → CLASSIFY → EXPLAIN → ENRICH → CORRELATE → SCORE
   → RESPOND → VERIFY → AUDIT → MONITOR → SCALE
```

---

## ✨ Features (by phase)

| Area | Capability | Phase |
|---|---|---|
| Foundation | Architecture, Docker stack, PostgreSQL schema, config, RBAC seed | ✅ **Phase 1** |
| Security | JWT auth, roles (ADMIN / SECURITY_ANALYST / VIEWER), audit API | Phase 2 |
| ML | XGBoost + Random Forest training, evaluation, model versioning | Phase 3 |
| XAI | SHAP explanations per prediction, dashboard visualization | Phase 4 |
| Telemetry | Zeek log parsers, Scapy capture, synthetic event generator | Phase 5 |
| CTI | Provider abstraction, local indicator DB, caching, resilience | Phase 6 |
| Detection | Risk scoring, correlation, alert + incident lifecycle | Phase 7 |
| SOAR | Playbooks, response policies, dry-run mode, audited actions | Phase 8 |
| Cloud | Boto3 provider, CloudWatch, guarded auto-scaling, security groups | Phase 9 |
| Dashboard | Full React SOC UI, WebSocket live feed, investigation pages | Phase 10 |

Safety defaults: **dry-run ON**, **auto-response OFF**, **AWS disabled** —
nothing acts on real infrastructure until you explicitly enable it.

---

## 🏗️ Architecture

See **[docs/architecture.md](docs/architecture.md)** for the full component
diagram, data flow, and design decisions, and
**[docs/database-design.md](docs/database-design.md)** for the schema.

```text
Zeek/Scapy → Features → ML (XGBoost/RF) → SHAP + CTI
    → Risk → Correlation → Alerts/Incidents
    → SOAR playbooks (dry-run/auto) → Audit → FastAPI → React SOC
                                                    ↕
                                     AWS CloudWatch / Auto Scaling
```

---

## 🧰 Technology stack

**Frontend:** React · Tailwind CSS · React Router · Axios · WebSocket · Recharts
**Backend:** Python · FastAPI · Pydantic · SQLAlchemy · Alembic · PostgreSQL · JWT
**ML/XAI:** scikit-learn · XGBoost · SHAP · pandas · numpy · joblib
**Security:** Zeek · Scapy · custom SOAR · Argon2id
**Cloud:** AWS · Boto3 · CloudWatch · EC2 · Auto Scaling · Security Groups
**Ops:** Docker · Docker Compose · pytest · ruff

---

## 🚀 Quick start

### Option A — Docker Compose (recommended)

```bash
cp .env.example .env          # optional; safe defaults are built in
docker compose up --build
```

| Service | URL |
|---|---|
| SOC dashboard (dev) | http://localhost:5173 |
| API + Swagger docs | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 (`cti` / `cti_dev_password`) |

Optional Zeek telemetry container:

```bash
docker compose --profile telemetry up --build
cp your-sample.pcap data/pcaps/   # logs appear in data/zeek-logs/
```

### Option B — Local (no Docker)

```bash
# 1. Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cp .env.example .env  # or export DATABASE_URL=postgresql+psycopg2://...

cd backend
alembic upgrade head            # create schema
python -m app.db.seed           # roles, policies, settings, admin
uvicorn app.main:app --reload   # http://localhost:8000

# 2. Frontend (second terminal)
cd frontend && npm install && npm run dev   # http://localhost:5173
```

**Default dev login** (change it!): `admin` / `AdminDev!2026`

---

## ⚙️ Environment variables

All configuration is environment-driven (see [`.env.example`](.env.example)
for the complete, commented list):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local Postgres | SQLAlchemy connection string |
| `JWT_SECRET` | dev placeholder | **must change** in production |
| `BOOTSTRAP_ADMIN_PASSWORD` | dev value | seeds admin on first start (empty = skip) |
| `DRY_RUN_MODE` | `true` | response actions are SIMULATED only |
| `AUTO_RESPONSE_ENABLED` | `false` | master switch for automated SOAR |
| `AWS_ENABLED` | `false` | no AWS calls until explicitly enabled |
| `CORS_ORIGINS` | localhost | comma-separated allowed origins |
| `ML_CONFIDENCE_THRESHOLD` | `0.75` | min confidence for auto-response |
| `RISK_WEIGHT_*` | see file | risk engine weights (must sum to 1.0) |
| `LOG_LEVEL` / `LOG_FORMAT` | `INFO` / `text` | `json` recommended in prod |

Never commit a real `.env` file — it is git-ignored.

---

## 🗄️ Database

- **20 tables** with foreign keys, unique constraints, and query indexes
  ([schema docs](docs/database-design.md))
- **Alembic migrations**: `cd backend && alembic upgrade head`
- **Idempotent seed**: `python -m app.db.seed`
  (3 roles · 21 permissions · 4 response policies · 12 settings · admin)
- Development can auto-create the schema on startup
  (`AUTO_CREATE_TABLES=true`); production should use migrations only.

---

## 🧪 Testing

```bash
# Backend (16 tests: config, health, error envelopes, ORM chain, seed)
cd backend && python -m pytest -v

# Lint
cd backend && ruff check app tests
```

Expected: `16 passed`.

---

## 📁 Project structure

```text
CTI/
├── frontend/            # React + Tailwind SOC dashboard (Vite)
├── backend/
│   ├── app/
│   │   ├── api/         # FastAPI routers (v1)
│   │   ├── core/        # config, logging, security, exceptions, enums
│   │   ├── db/          # session, base, seed
│   │   ├── models/      # SQLAlchemy models (one file per domain)
│   │   ├── schemas/     # Pydantic schemas
│   │   ├── ml/ cti/ soar/ cloud/ telemetry/ websocket/
│   │   └── main.py      # app factory
│   ├── alembic/         # migrations
│   ├── tests/           # pytest suite
│   ├── Dockerfile
│   └── requirements*.txt
├── ml/                  # datasets / training / models (binaries git-ignored)
├── zeek/                # Zeek container entrypoint + configs
├── data/                # pcap inbox + zeek logs (runtime)
├── deployment/          # docker + aws notes
├── docs/                # architecture, database design, (per-phase docs)
├── scripts/
├── docker-compose.yml
├── .env.example
└── Makefile             # make up / test / lint / migrate / seed
```

---

## 🔐 Security considerations

- Argon2id password hashing; never plaintext, never logged
- RBAC: 21 permission codes across 3 roles; enforced per endpoint (Phase 2)
- Secrets only via environment variables; `.env` git-ignored
- SOAR actions run through a **typed action registry** — no shell execution
- Dry-run default: blocks/rate-limits are recorded as `SIMULATED`
- Append-only `audit_logs` for every sensitive operation
- SQL injection protected by SQLAlchemy bound parameters; input validated by
  Pydantic; CORS restricted to explicit origins; secure headers set
- AWS least-privilege guidance in [deployment/aws/README.md](deployment/aws/README.md)

---

## 📚 Documentation

| Document | Content |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Components, data flow, phases, safety decisions |
| [docs/database-design.md](docs/database-design.md) | ER model, tables, indexes, seeds |
| [deployment/docker/README.md](deployment/docker/README.md) | Compose service notes |
| [deployment/aws/README.md](deployment/aws/README.md) | AWS resource map + cost safety |
| [zeek/README.md](zeek/README.md) | Telemetry container usage |
| `http://localhost:8000/docs` | Live OpenAPI documentation |

Further docs (ml-pipeline, soar-design, threat-model, api-documentation,
deployment, testing, project-demo) are added in their respective phases.

---

## 🗺️ Roadmap

Development follows the 13-phase plan in
[docs/architecture.md §8](docs/architecture.md#8-phase-map) —
**Phase 1 (this milestone)** delivers architecture, repository structure,
Docker infrastructure, database schema, configuration system, and the
development environment with a passing test suite.

---

## 📄 License

MIT — see [LICENSE](LICENSE).
