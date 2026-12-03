# Gate A workflow engine - common tasks
PY ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
export DATABASE_URL ?= postgresql+psycopg://gatea:gatea@localhost:5432/gatea

.PHONY: up down demo venv db dev mcp worker test test-unit lint

up:            ## Docker: postgres + api + mock-mcp + worker + frontend
	docker compose -f ../docker-compose.yml up --build -d
	@echo "API http://localhost:8000/docs | Workbench http://localhost:5173 | Mock MCP http://localhost:8001/tools"

down:
	docker compose -f ../docker-compose.yml down -v

demo:          ## End-to-end EXAMPLE run against the running stack
	./scripts/e2e_demo.sh

venv:
	$(PY) -m venv $(VENV) && $(BIN)/pip install -q -r requirements-dev.txt

db:            ## Postgres 16 only (Docker)
	docker compose -f ../docker-compose.yml up -d postgres

dev: venv      ## Local API on :8000 (needs Postgres at DATABASE_URL)
	$(BIN)/python -m app.migrate && $(BIN)/python -m app.seed
	$(BIN)/uvicorn app.main:app --reload --port 8000

mcp:           ## Local mock Client MCP on :8001
	$(BIN)/uvicorn mock_mcp.server:app --port 8001

worker:        ## Local reference AI agent worker
	$(BIN)/python -m worker.agent_worker

demo-local:    ## Demo without Docker (API + mock MCP already running); worker runs inline
	DEMO_RUN_WORKER=1 PYTHON=$(BIN)/python ./scripts/e2e_demo.sh

test:          ## All tests (Postgres-backed tests need DATABASE_URL reachable)
	DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://gatea:gatea@localhost:5432/gatea_test} $(BIN)/pytest

test-unit:     ## Contract/schema/mock-MCP tests only, no database
	$(BIN)/pytest tests/test_schemas.py tests/test_examples.py tests/test_mock_mcp.py

lint:
	$(BIN)/ruff check app mock_mcp worker tests ../contracts ../agent-instructions
