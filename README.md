# ReguLens AI

**Regulatory Change & Compliance Copilot** — a production-style MVP that turns regulatory documents into source-grounded obligations, policy/control gaps, draft corrective actions, and a human-approved remediation record.

> **SYNTHETIC DEMO DATA – NOT AN OFFICIAL REGULATORY INTERPRETATION.**
> Every AI result is advisory. Nothing is approved automatically. A compliance officer or admin must explicitly approve each finding and action.

---

## Live Demo : https://regulens-api-ohf8.onrender.com/login

## 1. What is implemented

| Capability | Details |
| --- | --- |
| Ingestion | PDF, DOCX and TXT upload plus URL ingestion; PyMuPDF extraction, Tesseract OCR fallback, text cleaning, metadata parsing, deduplication by SHA-256 |
| Clause store | Numbered clauses with original text and exact source offsets; citations are built only from these persisted rows |
| Obligation extraction | Obligation type, responsible role, deadline, deadline basis, evidence requirement, confidence, review flags |
| Policy & control mapping | Policy upload, CSV control import, ranking/retrieval, mapping status and rationale |
| Gap & risk analysis | Source-grounded gap drafts, severity, rationale, confidence bands, low-confidence review routing |
| Action plans | Corrective-action drafts with evidence requirements, owner, suggested/approved due dates and status transitions |
| Human review | Explicit approve / reject / edit / request-reanalysis endpoints with immutable review history; unverified citations block decisions |
| Audit trail | Actor, entity, action, previous/new values, reason and timestamp for material changes |
| Dashboard | Database-backed KPIs, severity/compliance/regulator charts, deadlines, recent activity, review queue |
| Policy Q&A | Retrieval-grounded answers with citations or explicit `insufficient_evidence`; no free-form legal conclusions |
| Workflow | YAML-configured 10-step pipeline with persisted run/step state, retries, optional-step partial completion and resume |
| Provider boundary | Provider-neutral LLM interface with offline deterministic mock and configurable OpenAI structured-output provider |
| Frontend | React/TypeScript console with 10 sections, TanStack Query, RHF/Zod forms, Recharts, light/dark/system themes |
| Security | bcrypt password hashing, JWT, RBAC, Pydantic validation, CORS, env-only secrets, untrusted-document handling |

Detailed design: [`docs/architecture.md`](docs/architecture.md) · API: [`docs/api.md`](docs/api.md) · Walkthrough: [`docs/demo-workflow.md`](docs/demo-workflow.md) · Final report: [`docs/final-delivery-report.md`](docs/final-delivery-report.md)

---

## 2. Repository structure

```text
regulens-ai/
├── apps/
│   ├── api/
│   │   ├── alembic/                    # schema migrations
│   │   ├── app/
│   │   │   ├── agents/                 # seven provider-neutral agents + contracts
│   │   │   ├── api/                    # FastAPI routes and dependencies
│   │   │   ├── core/                   # config, security, RBAC, exceptions
│   │   │   ├── database/               # base, session, seed
│   │   │   ├── document_processing/    # PDF/DOCX/TXT, OCR, cleaner, splitter
│   │   │   ├── integrations/llm/       # mock + OpenAI providers, factory
│   │   │   ├── models/                 # SQLAlchemy ORM models and enums
│   │   │   ├── orchestration/          # workflow runner, registry, YAML builder
│   │   │   ├── repositories/           # filtered/sorted SQL access
│   │   │   ├── retrieval/              # citations, embeddings, policy retrieval
│   │   │   ├── schemas/                # Pydantic request/response schemas
│   │   │   ├── services/               # transactional use cases and gates
│   │   │   └── utils/                  # rules and confidence helpers
│   │   ├── tests/                      # pytest API/service/workflow tests
│   │   ├── alembic.ini
│   │   ├── pyproject.toml
│   │   └── requirements.txt
│   └── web/                            # React/TypeScript/Vite frontend
├── data/
│   ├── regulations/                    # synthetic source documents
│   ├── policies/policy_handbook.md
│   ├── controls/control_register.csv
│   ├── system-inventory/systems.csv
│   └── sample-data/
├── docs/
│   ├── architecture.md
│   ├── api.md
│   └── demo-workflow.md
├── packages/
│   ├── ai-contracts/                   # shared Pydantic output contracts
│   ├── compliance-rules/               # transparent advisory rules
│   ├── shared-config/                  # workflow.yaml + confidence.json
│   └── shared-types/                   # shared TypeScript types
├── scripts/                            # local helper scripts
├── .github/workflows/ci.yml
├── docker-compose.yml
├── Dockerfile
├── .env.example
└── package.json
```

---

## 3. Agent workflow

```text
document_ingestion
  → clause_extraction
  → obligation_extraction
  → policy_retrieval
  → control_mapping
  → gap_analysis
  → risk_assessment
  → action_plan_generation
  → citation_verification
  → PENDING_HUMAN_REVIEW  ← explicit officer/admin decision required
```

Each step is configured in [`packages/shared-config/workflow.yaml`](packages/shared-config/workflow.yaml). `WorkflowRunner` persists status, attempts, input/output and errors in `workflow_runs` and `workflow_step_runs`. Failed non-optional steps fail the run; optional failures yield `PARTIAL`; completed steps are skipped when resuming.

**Citation gate:** a finding can be approved only when its obligation text still matches the stored clause verbatim (after normalisation). A mismatch sets `CITATION_UNVERIFIED` and returns HTTP `409 CITATION_UNVERIFIED`.

**Confidence:** all scores are clamped to `[0, 1]`. Thresholds are configurable in `.env` and `packages/shared-config/confidence.json`. Scores express model uncertainty only — never a legal conclusion.

---

## 4. API surface

All routes are under `/api/v1`; interactive docs are at `http://localhost:8000/docs`.

```text
auth         GET /health, POST /auth/login, POST /auth/register, GET /auth/me
regulations  POST /upload, POST /url, GET /, GET /{id}, GET /{id}/clauses,
             POST /{id}/extract-obligations, POST /{id}/analyze
obligations  GET /, GET /{id}, GET /{id}/citations
policies     POST /upload, GET /, GET /{id}
controls     POST /import, GET /, GET /{id}
findings     POST /analyze, GET /, GET /{id}, PATCH /{id}
action-plans POST /generate, GET /, GET /{id}, PATCH /{id}
reviews      POST /{finding_id}/approve, /reject, /edit, /request-reanalysis;
             GET /{finding_id}/history
audit-logs   GET /, GET /{id}
dashboard    GET /summary, /severity-distribution, /compliance-status,
             /regulator-summary, /upcoming-deadlines, /recent-activity,
             /review-queue
qa           POST /ask
```

Full request/response details, roles and error codes: [`docs/api.md`](docs/api.md).

---

## 5. Database schema

Alembic revisions: `c33111010950_initial_schema.py` → `b6173084c7ef_finding_target_due_date.py`.

```text
users ─┬─< controls (owner)
       ├─< action_items (assigned/approved)
       ├─< reviews
       └─< audit_logs

regulatory_documents ─< regulatory_clauses ─< obligations ─< findings ─┬─< action_items
                                                                      └─< reviews

internal_policies ─< findings
controls ─< findings
workflow_runs ─< workflow_step_runs
embeddings (entity_type, entity_id, model, vector JSON)
```

Key state fields: `processing_status`, `extraction_status`, `review_status`, `citation_status`, `mapping_status`, `severity`, `action status`. Approval is always written by the review service, never by an agent or seed operation.

The default `VECTOR_BACKEND=python` computes cosine similarity from stored JSON vectors, so PostgreSQL does not require the pgvector extension. Set `VECTOR_BACKEND=pgvector` when using the provided pgvector Docker image with the extension enabled.

---

## 6. Quick start

### Option A — Deploy to Render (24/7 Available Blueprint)

Deploy the entire stack with one click using the Render Blueprint [`render.yaml`](render.yaml):
- **Web Service (`regulens-api`)**: FastAPI backend in Docker container with PyMuPDF and Tesseract OCR.
- **Static Site (`regulens-web`)**: React 18 / Vite frontend on Render's global Edge CDN.
- **Database (`regulens-db`)**: Managed PostgreSQL with auto-migrations and synthetic data seeding.
- **24/7 Keep-Alive**: Multi-layer keep-alive (built-in background pinger + GitHub Actions) prevents the 15-minute inactivity spin-down on Render's free tier.

Detailed guide: [`docs/deployment-render.md`](docs/deployment-render.md).

### Option B — Docker Compose

```bash
cp .env.example .env
# set a long random JWT_SECRET for anything beyond local use
docker compose up --build
```

Services:

| Service | URL |
| --- | --- |
| API | http://localhost:8000/docs |
| Web | http://localhost:5173 |

The API container runs `alembic upgrade head`, seeds synthetic data, then starts Uvicorn. The web container installs npm dependencies and starts Vite.

### Option C — Local development

Prerequisites: Python 3.13, Node.js 22+, PostgreSQL 14+ (pgvector optional).

```powershell
# from repository root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps\api\requirements.txt

Copy-Item .env.example .env
# Edit .env: DATABASE_URL, JWT_SECRET, LLM_PROVIDER=mock

cd apps\api
python -m alembic upgrade head
python -m app.database.seed
python -m uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd apps\web
npm install
npm run dev
```

macOS/Linux equivalents use `source .venv/bin/activate` and forward slashes.

To force a completely fresh demo database:

```powershell
& 'C:\Program Files\PostgreSQL\17\bin\psql.exe' -h localhost -U postgres -d regulens_ai `
  -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;'
cd apps\api
python -m alembic upgrade head
python -m app.database.seed
```

---

## 7. Demo credentials

| Role | Email | Password |
| --- | --- | --- |
| Compliance Officer | `officer@regulens.demo` | `DemoPass123!` |
| Control Owner | `owner@regulens.demo` | `DemoPass123!` |
| Viewer | `viewer@regulens.demo` | `DemoPass123!` |
| Admin | `admin@regulens.demo` | `DemoPass123!` |

Development-only credentials. Rotate them and set a real `JWT_SECRET` before any non-local deployment.

Expected clean seed state: **5** documents, **28** clauses, **23** obligations, **11** policy sections, **18** controls, **23** pending findings, **23** action drafts, **4** users, **5** completed workflow runs and **50** completed workflow steps (10 configured steps per document).

---

## 8. Verification

Run from the appropriate package directory:

```powershell
# apps/api
python -m pytest -q
python -m ruff check app tests
python -m mypy app --ignore-missing-imports

# apps/web
npm run lint
npm test -- --run
npm run build
npx playwright test
```

### Results actually executed on this machine

| Check | Command | Result |
| --- | --- | --- |
| Backend tests | `python -m pytest -ra` (from `apps/api`) | **25 passed** in 39.12s |
| Backend lint | `python -m ruff check app tests` (from `apps/api`) | **All checks passed** |
| Frontend typecheck | `npm run lint` / `npm run typecheck` (from `apps/web`) | **Passed** — no TypeScript errors |
| Frontend unit tests | `npm test -- --reporter=dot` (from `apps/web`) | **3 files, 15 tests passed** |
| Frontend build | `npm run build` (from `apps/web`) | **Passed** — 2301 modules transformed; chunk-size warning only |
| Browser E2E | `npx playwright install chromium`, then `npx playwright test` (from `apps/web`) with the API running on port 8000 | **5 passed** in 13.5s (login, invalid credentials, navigation, filters, approval) |
| Migration/seed | `python -m alembic upgrade head` + `python -m app.database.seed` after schema reset | **Passed** — Alembic head `b6173084c7ef`, 5 workflows / 50 steps |
| Live API & workflow | real `uvicorn` + authenticated requests to all endpoints; approval, review history, RBAC 403s, Q&A citations and dashboard recalculation | **Passed** — persisted data returned |
| Demo database | reset, migrate, seed after E2E mutations | **Passed** — 4 users, 5 documents, 23 findings (all PENDING/VERIFIED), 23 action drafts, 5 completed runs / 50 completed steps |

Playwright starts only Vite through its `webServer` config, so start the API (`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` from `apps/api`) before `npx playwright test`. Docker Compose was not executed because Docker is unavailable locally. `mypy` was run but reports SQLAlchemy string-annotation false positives; it is not a gating check. Full evidence and limitations are in the [final delivery report](docs/final-delivery-report.md).

**Troubleshooting — login shows `Request failed (500)`:** Vite proxies `/api` to `http://localhost:8000`. If the API process is not running, the proxy logs `http proxy error: /api/v1/auth/login → ECONNREFUSED` and returns HTTP 500 to the browser. Start the API with the Uvicorn command above and retry; there is no backend authentication exception in this case. Invalid credentials correctly return HTTP 401 with `Invalid email or password`.

Automated CI is defined in `.github/workflows/ci.yml`. No test result should be inferred from the presence of a test file alone.

---

## 9. Limitations

- The mock provider uses deterministic lexical rules. It is useful for demos and offline testing, but it is **not** a legal or regulatory opinion.
- `sentence_transformers` is not installed in the local verification environment; the portable deterministic hashing embedding fallback was used.
- The local PostgreSQL installation did not have pgvector enabled; `VECTOR_BACKEND=python` was used. The pgvector path remains available for the Compose image.
- Redis is optional: durable workflow state is in PostgreSQL.
- Public registration defaults to `VIEWER`; elevated roles require an officer/admin token.
- Viewer accounts cannot open detailed findings by design; they can see aggregate dashboards and permitted lists.
- Playwright browser binaries are configured but may need `npx playwright install chromium` on a fresh machine.
- The `mypy` pass is informational; SQLAlchemy's string relationship annotations produce known false positives in this MVP. Ruff and the executed test suites are the gating checks.
- Regulatory monitoring is disabled by default (`ENABLE_REGULATORY_MONITORING=false`); there is no live regulator feed integration in this MVP.
