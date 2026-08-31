# NEXUS — CONTRIBUTING.md
## Coding Standards, PR Requirements, and Development Workflow

---

## Getting Started

```bash
# Clone
git clone <repo-url>
cd nexus

# Environment
cp .env.example .env  # then fill in values (never commit .env)
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Start services
docker compose up -d

# Verify
make lint && make typecheck && make test
```

---

## Coding Standards

### Python (applies to all `packages/` and `apps/api/`)

| Rule | Enforcement |
|------|------------|
| Python 3.12+ only | `pyproject.toml` requires-python |
| ruff for lint + format | `make lint` |
| mypy strict mode | `make typecheck` |
| All functions have type annotations | mypy |
| No bare `dict` / `list` return types | mypy |
| Pydantic v2 for all data models | reviewed in PR |
| No f-strings in SQL | reviewed in PR + ruff rule |
| Parameterized queries only | reviewed in PR |
| No `# type: ignore` without comment | reviewed in PR |

### TypeScript (applies to `apps/web/`)

- TypeScript strict mode (`"strict": true` in tsconfig.json)
- No `any` types without explicit justification in a comment
- All API responses validated with Zod schemas
- No API keys or secrets in frontend code — use environment variables
- ESLint with `next/core-web-vitals` rules

### SQL

- All migrations via Alembic — no raw DDL in application code
- All geospatial data in EPSG:4326 (WGS84) with source CRS recorded
- Migrations are forward-only unless explicitly approved for rollback

---

## Branch Naming

```
feat/M1-domain-models
feat/M2-fixture-ingestion
fix/leakage-test-failure
fix/coal-stock-schema-drift
chore/update-dependencies
docs/update-model-card
test/add-hallucination-suite
```

Format: `{type}/{milestone-or-description-in-kebab-case}`

---

## Commit Messages (Conventional Commits)

```
feat(domain): add Plant entity with Pydantic v2 validators
fix(features): prevent temporal leakage in coal stock join
test(features): add leakage test for weather features
docs(model-card): update AUC metrics from MLflow run abc123
chore(deps): upgrade xgboost to 2.1.0
```

Types: `feat`, `fix`, `test`, `docs`, `chore`, `refactor`, `perf`, `ci`

---

## PR Requirements

Every PR must:

1. **Pass CI**: `make lint && make typecheck && make test` all green
2. **Include tests**: New code in `packages/` or `apps/api/` must have corresponding tests in `tests/`
3. **Stay within freeze boundary**: Only touch files in the active milestone's freeze boundary (see `AGENTS.md`)
4. **Update documentation**: If a component is added or changed, update `ARCHITECTURE.md` or the relevant wiki page
5. **No fabricated metrics**: If MODEL_CARD.md is updated, all metrics must trace to a logged MLflow run ID
6. **Pass all Anti-Slop Gates**: Demo command run, exit code pasted in PR description

### PR Description Template

```markdown
## Summary
[What this PR does in 1–3 sentences]

## Milestone
[Active milestone from CURRENT.md]

## Demo Command Output
```
$ [demo command]
Exit code: 0
[paste last 20 lines of output]
```

## Anti-Slop Gates
- [x] Gate 1: Read CURRENT.md before writing code
- [x] Gate 2: Demo command defined
- [x] Gate 3: Demo command run, exit code pasted above
- [x] Gate 4: No fabricated data or metrics in output
- [x] Gate 5: All INV-00X invariants satisfied

## Files Changed
[List of files — must be within freeze boundary]
```

---

## Testing Standards

- All tests in `tests/` directory, mirroring `packages/` and `apps/` structure
- `pytest` only — no `unittest`, no `nose`
- No network calls in unit tests — use fixture data or mocks
- Leakage tests are mandatory for all feature engineering code (see `wiki/concepts/temporal-leakage.md`)
- Test file naming: `test_{module_name}.py`
- Tests must pass in isolation (no state shared between test functions)
- Coverage is not the goal — behavior coverage is. Write tests that catch real failures.

### Mandatory Test Categories

| Category | Location | When Required |
|----------|---------|--------------|
| Domain model validation | `tests/domain/` | All new entities (M1+) |
| Data contract validation | `tests/pipelines/` | All new sources (M2+) |
| Leakage test | `tests/features/` | All feature engineering (M4+) |
| API schema validation | `tests/api/` | All new endpoints (M6+) |
| Hallucination safeguard | `tests/agent/` | All agent outputs (Phase 3+) |

---

## Secrets and Security

See `SECURITY.md` for full rules. Summary:
- No secrets in code, comments, or commit messages
- All secrets in environment variables only
- `.env` is gitignored — never commit it
- Use `.env.example` for documentation (keys only, no values)

---

## Local Development Commands

```bash
make demo          # Full demo from clean state
make test          # Run all tests
make lint          # ruff check + format check
make typecheck     # mypy strict
make migrate       # Run Alembic migrations
make ingest-fixtures  # Load fixture data
make validate-data    # Run data quality checks
make features      # Run feature extraction
make train         # Train baseline model
make api           # Start FastAPI server (background)
make web           # Start Next.js dev server
make docker-up     # docker compose up -d
make docker-down   # docker compose down
```
