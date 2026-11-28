# EpiCare developer commands. Run from the repository root.
# Requires: Docker (Compose v2), uv, Node 20 + pnpm. See README.md.

SHELL := /bin/sh
COMPOSE := docker compose -f infra/compose.yaml --env-file .env
API := apps/api
AI := apps/ai
WEB := apps/web

.DEFAULT_GOAL := help
.PHONY: help up down logs ps migrate revision test test-api test-ai test-web test-e2e \
        lint fmt openapi gen-api seed install

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install: ## Install local toolchains' deps (api, ai, web) for tests/lint/IDE
	cd $(API) && uv sync
	cd $(AI) && uv sync
	cd $(WEB) && pnpm install --frozen-lockfile

# ------------------------------------------------------------------ stack
up: ## Build and start all containers, wait until healthy
	$(COMPOSE) up -d --build --wait

down: ## Stop containers (keeps volumes; add `-v` manually to wipe data)
	$(COMPOSE) down

logs: ## Follow logs of all services
	$(COMPOSE) logs -f --tail=200

ps: ## Show container status
	$(COMPOSE) ps -a

# ------------------------------------------------------------------ database
migrate: ## Apply migrations (alembic upgrade head) inside the api container
	$(COMPOSE) exec api alembic upgrade head

revision: ## New migration from the host: make revision m="add patient table"
	@test -n "$(m)" || (echo 'usage: make revision m="message"' && exit 1)
	cd $(API) && uv run alembic revision --autogenerate -m "$(m)"

seed: ## Load dev seed data (no-op until domain tables exist)
	@echo "seed: nothing to load yet (no domain tables)."

# ------------------------------------------------------------------ quality
test: test-api test-ai test-web ## Run all unit/integration tests (needs `make up`)

test-api:
	cd $(API) && uv run pytest -q

test-ai:
	cd $(AI) && uv run pytest -q

test-web:
	cd $(WEB) && pnpm test

test-e2e: ## Playwright smoke test (first run: pnpm -C apps/web exec playwright install chromium)
	cd $(WEB) && pnpm test:e2e

lint: ## ruff + mypy (api, ai); eslint + prettier + tsc (web)
	cd $(API) && uv run ruff check . && uv run ruff format --check . && uv run mypy
	cd $(AI) && uv run ruff check . && uv run ruff format --check . && uv run mypy
	cd $(WEB) && pnpm lint && pnpm format:check && pnpm typecheck

fmt: ## Auto-format and auto-fix everything
	cd $(API) && uv run ruff check --fix . && uv run ruff format .
	cd $(AI) && uv run ruff check --fix . && uv run ruff format .
	cd $(WEB) && pnpm lint --fix && pnpm format

# ------------------------------------------------------------------ contracts
openapi: ## Export OpenAPI schema to packages/api-types/openapi.json
	cd $(API) && uv run python scripts/export_openapi.py

gen-api: openapi ## Export OpenAPI and regenerate TypeScript types
	cd $(WEB) && pnpm gen:api
