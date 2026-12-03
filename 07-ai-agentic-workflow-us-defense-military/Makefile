# AI Agentic Workflow (US Defense and Military) - one-command tasks from the project root
.PHONY: up down logs demo validate test test-unit frontend-dev

up:          ## Full stack: Postgres 16 + API :8000 + mock Client MCP :8001 + AI agent worker + Workbench :5173
	docker compose up --build -d
	@echo "Workbench http://localhost:5173 | API docs http://localhost:8000/docs | Mock MCP http://localhost:8001/tools"

down:
	docker compose down -v

logs:
	docker compose logs -f api worker mock-mcp

demo:        ## Scripted end-to-end EXAMPLE run against the running stack (13 checks)
	cd backend && ./scripts/e2e_demo.sh

validate:    ## JSON contracts + business rules on the EXAMPLE outputs (stdlib only)
	python3 contracts/validate.py

test:        ## Backend test suite inside the API container (uses the gatea_test database)
	docker compose run --rm -u root -v $(CURDIR)/backend:/src -w /src -e REQUIRE_DB=1 -e DATABASE_URL=postgresql+psycopg://gatea:gatea@postgres:5432/gatea_test api sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q -p no:cacheprovider"

test-unit:   ## Contract / schema / mock-MCP tests on the host, no database needed
	cd backend && $(MAKE) venv test-unit

frontend-dev: ## Workbench in Demo / Mock mode with hot reload, no backend needed
	cd frontend && npm install && VITE_MOCK=1 npm run dev
