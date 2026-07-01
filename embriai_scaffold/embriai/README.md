# EmbriAI

AI-powered maternal and neonatal risk stratification for antenatal care (ANC) in Nigerian primary health care (PHC) facilities.

EmbriAI converts routinely collected ANC data — blood pressure, haemoglobin, gestational age, weight gain, obstetric history — into a three-tier risk classification (Low / Moderate / High) within ten seconds, at the point of care, with full explainability and an offline-capable deployment path for facilities with intermittent connectivity.

Full architecture documentation lives in **[`SYSTEM_DESIGN.md`](./SYSTEM_DESIGN.md)** — read that first. This README covers setup and day-to-day development.

## Architecture summary

EmbriAI is built around a deterministic, auditable classification core rather than a generative model:

1. A hard-coded **clinical rule engine** runs first and can unilaterally force a High-risk classification, regardless of what the ML model would predict.
2. Missing data is handled via **MICE imputation** with explicit flagging; near-threshold values pass through a **fuzzy-logic layer** rather than being hard-binarized.
3. **XGBoost** (with SHAP explainability) is the primary classifier; an **Explainable Boosting Machine (EBM)** is maintained in parallel as a glass-box regulatory alternative.
4. The codebase follows **Clean Hexagonal Architecture**: `core/` (domain models, ports, services) has zero external dependencies; `infrastructure/adapters/` implements `core/ports/` interfaces; `api/` is a thin FastAPI layer depending on `core/`, never the reverse.

This boundary is what makes the rule engine — the single most safety-critical piece of logic in the system — independently unit-testable with zero real database, model, or network involved. See `SYSTEM_DESIGN.md` section 11 for the full rationale and file-by-file structure.

## Project structure

```
embriai/
├── src/embriai/
│   ├── core/             # Domain layer — models, ports, services. No external deps.
│   ├── infrastructure/   # Adapters implementing core/ports/ (XGBoost, EBM, SQLite, Postgres, ...)
│   ├── api/               # FastAPI HTTP layer — routers, schemas, middleware
│   └── config/            # Settings, clinical_rules.yaml, variable_weights.yaml, locales/
├── scripts/                # Training, evaluation, data ingestion, FL orchestration
├── deploy/                 # Dockerfiles, Compose files (facility/district/NPHCDA tiers), CI
├── tests/
│   ├── unit/               # Mocked ports — no real DB/model/network
│   ├── integration/        # Real adapters against test DB/model
│   └── evaluation/         # Model performance vs. target clinical metrics
└── SYSTEM_DESIGN.md
```

## Setup

Requires Python 3.11+.

```bash
git clone <repository-url>
cd embriai
python -m venv .venv
source .venv/bin/activate

# Install with the extras you need. For most local development:
pip install -e ".[all]"

# Or a narrower install, e.g. just the API skeleton + ML stack:
pip install -e ".[ml,pdf,dev]"

cp .env.example .env
# Edit .env — see the comments in .env.example for what each variable does.
```

### Optional dependency groups

| Extra | Installs | Needed for |
|---|---|---|
| `ml` | xgboost, shap, interpret, scikit-learn, scikit-fuzzy, mlflow | Classification, explainability, calibration, drift monitoring |
| `pdf` | reportlab | Referral PDF generation |
| `integrations` | httpx | DHIS2 sync |
| `fl` | flwr | Federated learning rounds (Phase 3-4) |
| `postgres` | asyncpg | Cloud storage tier |
| `frontend` | streamlit | Health worker UI / programme dashboard |
| `offline-security` | pysqlcipher3 | AES-256-encrypted offline SQLite (D6) |
| `dev` | ruff, mypy, pytest, pytest-asyncio, pytest-cov | Local development and CI |
| `all` | everything above | Full local dev environment |

## Running locally

```bash
# Facility-tier mode (SQLite-backed, offline-capable):
export EMBRIAI_APP_ENV=facility
uvicorn embriai.api.main:app --reload

# Then visit http://localhost:8000/docs for the interactive API docs.
```

Note: as of this Phase 1 scaffold, several endpoints return `501 Not Implemented` with a structured `error_code` explaining what's pending (e.g. `AUTH_NOT_IMPLEMENTED`, `FACILITY_LOOKUP_NOT_IMPLEMENTED`) — see `SYSTEM_DESIGN.md` section 10 (Implementation Roadmap) for what's expected to land in each phase, and search the codebase for `TODO(Phase N)` comments for the specific blockers.

## Running tests

```bash
# Unit tests only (fast, no external services required):
pytest tests/unit -v

# Unit + integration (requires a local Postgres if you want the Postgres
# integration tests to run — currently skipped pending the driver
# decision documented in infrastructure/adapters/postgres_adapter.py):
pytest tests/unit tests/integration -v

# With coverage (CI enforces >=80%):
pytest tests/unit tests/integration --cov=src/embriai --cov-report=term-missing

# Evaluation tests (model performance vs. clinical targets) are skipped
# until a trained model and the Phase 4 validation dataset exist:
pytest tests/evaluation -v
```

Linting and type checking:

```bash
ruff check src/ tests/ scripts/
ruff format src/ tests/ scripts/
mypy src/embriai
```

## Deployment

Three deployment tiers, per `SYSTEM_DESIGN.md` D13:

```bash
# Facility tier — single container, SQLite, offline-capable
docker compose -f deploy/docker-compose.facility.yml up

# District/state tier — adds PostgreSQL + MLflow
docker compose -f deploy/docker-compose.district.yml up

# NPHCDA cloud tier (Phase 5) — adds federated learning server
docker compose -f deploy/docker-compose.nphcda.yml up
```

CI/CD pipeline definition is at `deploy/ci/github-actions.yml` (copy to `.github/workflows/ci.yml` at repo root): lint → typecheck → test (≥80% coverage) → build → deploy.

## Clinical governance note

`src/embriai/config/clinical_rules.yaml` (the hard-coded clinical rule thresholds) and `src/embriai/config/variable_weights.yaml` (the variable weight table) are **versioned, clinically-reviewed configuration**, not ordinary application config. Any change to either file requires sign-off from the clinical advisory group — see the change-control header at the top of each file. Do not edit clinical thresholds as part of an unrelated engineering change.

## Status

This repository, as scaffolded, corresponds to **Phase 1** readiness per the implementation roadmap in `SYSTEM_DESIGN.md` section 10 — the rule engine, preprocessing pipeline, XGBoost adapter, and API skeleton are implemented to a working-but-incomplete standard with `TODO(Phase N)` markers throughout. Phase 2-5 adapters (EBM, Flower, MLflow, DHIS2) are stubbed at the port/interface level so the architecture is correct from day one.
