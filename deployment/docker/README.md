# Docker deployment notes

The canonical stack definition lives at the repository root:

- `docker-compose.yml` — services: `postgres`, `backend`, `frontend` (+ optional `zeek` profile)
- `backend/Dockerfile` — Python 3.11 slim, non-root user, healthcheck
- `frontend/Dockerfile` — multi-stage: `dev` (Vite) / `prod` (nginx)

```bash
# development stack
docker compose up --build

# with Zeek telemetry container
docker compose --profile telemetry up --build
```

Production frontend image:

```bash
docker build --target prod -t cti-frontend:prod ./frontend
```
