# AI-Driven Cyber Threat Intelligence Platform — developer shortcuts
.PHONY: up down logs ps test lint migrate seed backend frontend clean

up:            ## Start the full stack (Docker Compose)
	docker compose up --build -d

down:          ## Stop the full stack
	docker compose down

logs:          ## Tail all service logs
	docker compose logs -f

ps:            ## Show service status
	docker compose ps

test:          ## Run backend test suite
	cd backend && python -m pytest -v

lint:          ## Run ruff over backend code
	cd backend && ruff check app tests

migrate:       ## Apply database migrations
	cd backend && alembic upgrade head

seed:          ## Idempotently seed reference data (roles/policies/settings/admin)
	cd backend && python -m app.db.seed

backend:       ## Run the API locally (needs DATABASE_URL in env / .env)
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:      ## Run the Vite dev server locally
	cd frontend && npm run dev

clean:         ## Remove local dev artifacts
	rm -f backend/dev.db
	rm -rf frontend/dist
