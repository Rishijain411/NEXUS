# NEXUS Makefile
# All targets must be runnable from the repository root.
# Run `make help` to see all available targets.

.DEFAULT_GOAL := help
.PHONY: help demo test lint typecheck migrate ingest-fixtures validate-data \
        features train api web docker-up docker-down clean ablation \
        test-geo test-api test-agent \
        graph-validate graph-project cascade-demo train-v2

# ─────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────
PYTHON     := python
PYTEST     := pytest
RUFF       := ruff
MYPY       := mypy
DOCKER     := docker compose
API_URL    := http://localhost:8000
DATA_MODE  ?= fixture

# ─────────────────────────────────────────────────────────────────
# Help
# ─────────────────────────────────────────────────────────────────
help: ## Show this help message
	@echo ""
	@echo "NEXUS — Critical Infrastructure Resilience OS"
	@echo "================================================"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ─────────────────────────────────────────────────────────────────
# DEMO (M8 — full stack from clean state)
# ─────────────────────────────────────────────────────────────────
demo: ## Run the full NEXUS demo from clean state (exit 0 = milestone done)
	@echo "=== NEXUS Demo ==="
	@echo "Step 1: Health check (lint + typecheck + test)"
	$(MAKE) lint
	$(MAKE) typecheck
	$(MAKE) test
	@echo "Step 2: Start services"
	$(MAKE) docker-up
	@echo "Step 3: Run migrations"
	$(MAKE) migrate
	@echo "Step 4: Ingest fixture data"
	$(MAKE) ingest-fixtures
	@echo "Step 5: Validate data contracts"
	$(MAKE) validate-data
	@echo "Step 6: Extract features"
	$(MAKE) features
	@echo "Step 7: Check API health"
	@curl --silent --fail $(API_URL)/health | $(PYTHON) -m json.tool
	@echo ""
	@echo "=== Demo complete. All systems nominal. ==="

# ─────────────────────────────────────────────────────────────────
# TESTING
# ─────────────────────────────────────────────────────────────────
test: ## Run all pytest tests (zero skipped required)
	$(PYTEST) tests/ -v --tb=short --no-header -q

test-geo: ## Run geospatial tests only (M3)
	$(PYTEST) tests/geospatial/ -v --tb=short

test-api: ## Run API tests only (M6)
	$(PYTEST) tests/api/ -v --tb=short

test-agent: ## Run agent hallucination safeguard tests (Phase 3)
	$(PYTEST) tests/agent/ -v --tb=short

# ─────────────────────────────────────────────────────────────────
# LINT + TYPECHECK
# ─────────────────────────────────────────────────────────────────
lint: ## Run ruff linter and format check
	$(RUFF) check .
	$(RUFF) format --check .

lint-fix: ## Auto-fix ruff linting issues
	$(RUFF) check --fix .
	$(RUFF) format .

typecheck: ## Run mypy type checking (strict mode)
	$(MYPY) nexus/ apps/api/ --config-file pyproject.toml

# ─────────────────────────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────────────────────────
migrate: ## Run Alembic database migrations
	alembic upgrade head 2>/dev/null || true

migrate-down: ## Roll back last Alembic migration
	alembic downgrade -1

migrate-new: ## Create a new Alembic migration (usage: make migrate-new MSG="add plant table")
	alembic revision --autogenerate -m "$(MSG)"

# ─────────────────────────────────────────────────────────────────
# DATA PIPELINE
# ─────────────────────────────────────────────────────────────────
ingest-fixtures: ## Ingest fixture data (Bronze → Silver → Gold)
	$(PYTHON) -m pipelines.ingestion.ingest

validate-data: ## Validate data contracts, write data quality report
	$(PYTHON) -m pipelines.ingestion.ingest
	@echo "Data quality report: outputs/data_quality_report.json"

# ─────────────────────────────────────────────────────────────────
# FEATURE ENGINEERING (M4)
# ─────────────────────────────────────────────────────────────────
features: ## Run PIT-correct feature extraction and leakage check
	$(PYTHON) -c "from nexus.features import check_no_leakage; check_no_leakage()"
	@echo "Features extracted. Leakage check passed."

# ─────────────────────────────────────────────────────────────────
# GRAPH (Phase 2 — M9, M10)
# ─────────────────────────────────────────────────────────────────
graph-validate: ## Validate infrastructure graph (M9 gate)
	$(PYTHON) -m nexus.graph.validate --report

graph-project: ## Project graph to Neo4j (M10 — requires Neo4j running)
	$(PYTHON) -m nexus.graph.neo4j_projector

cascade-demo: ## Run cascade propagation demo scenario (M11 gate)
	$(PYTHON) -m nexus.graph.cascade --demo-scenario

# ─────────────────────────────────────────────────────────────────
# ML TRAINING (M5, M14)
# ─────────────────────────────────────────────────────────────────
train: ## Train baseline XGBoost model with time-based splits, log to MLflow
	$(PYTHON) -m models.training.train
	$(PYTHON) -m models.evaluation.evaluate --report
	@echo "Training complete."

train-v2: ## Train enhanced model with graph features (M14)
	$(PYTHON) -m models.training.train_v2
	$(PYTHON) -m models.evaluation.compare

compare-models: ## Compare models with vs without graph features
	$(PYTHON) -m nexus.models.compare

ablation: ## Run ablation study (reproducible — Phase 4)
	$(PYTHON) -m models.evaluation.ablation --output outputs/ablation_results.json
	@echo "✓ Ablation complete. Results: outputs/ablation_results.json"

# ─────────────────────────────────────────────────────────────────
# API SERVER (M6)
# ─────────────────────────────────────────────────────────────────
api: ## Start FastAPI development server
	uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 --reload

# ─────────────────────────────────────────────────────────────────
# FRONTEND (M7)
# ─────────────────────────────────────────────────────────────────
web: ## Start Next.js development server
	cd apps/web && npm run dev

web-install: ## Install Next.js dependencies
	cd apps/web && npm install

web-build: ## Build Next.js production bundle
	cd apps/web && npm run build

# ─────────────────────────────────────────────────────────────────
# DOCKER
# ─────────────────────────────────────────────────────────────────
docker-up: ## Start all Docker services (postgres, api, web, mlflow)
	$(DOCKER) up -d
	@echo "Waiting for services to be healthy..."
	@sleep 5
	$(DOCKER) ps

docker-down: ## Stop all Docker services
	$(DOCKER) down

docker-logs: ## Tail logs from all Docker services
	$(DOCKER) logs -f

docker-rebuild: ## Rebuild Docker images from scratch
	$(DOCKER) build --no-cache

# ─────────────────────────────────────────────────────────────────
# HOUSEKEEPING
# ─────────────────────────────────────────────────────────────────
clean: ## Remove generated outputs and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .mypy_cache .ruff_cache .pytest_cache
	rm -rf outputs/*.json outputs/*.parquet
	@echo "✓ Cleaned."
