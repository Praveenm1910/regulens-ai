# ReguLens AI — Final Delivery Report

**Date:** 2026-11-27  
**Scope:** Regulatory Change & Compliance Copilot full-stack MVP (existing implementation preserved, verified, and completed).  
**Status:** Delivered. All executed checks pass; the demo database is left in its documented clean seed state.

> **Synthetic demo data — not an official regulatory interpretation.** All AI output is advisory. Approvals are explicit human actions and are blocked unless the source citation verifies against the stored clause.

---

## 1. Executive summary

ReguLens AI converts regulatory documents into source-grounded obligations, internal policy/control mappings, gap findings, draft corrective actions, and an immutable human-review/audit record. The delivered monorepo contains:

- A React 18 / TypeScript / Vite console with ten navigable sections.
- A FastAPI / SQLAlchemy / Alembic / PostgreSQL API with RBAC, JWT, validation, and an append-only audit log.
- Seven provider-neutral AI agents running through a YAML-configured ten-step workflow with persisted run/step state.
- Deterministic offline mock LLM and embedding backends, plus a configurable OpenAI structured-output provider boundary.
- Synthetic seed data, documentation, CI configuration, and Docker/Compose deployment files.

No API keys, tokens, or real credentials are committed. The local verification used the offline mock provider and local PostgreSQL.

---

## 2. Repository structure

```text
regulens-ai/
├── apps/api/
│   ├── alembic/                    # c33111010950 → b6173084c7ef
│   ├── app/
│   │   ├── agents/                 # seven agents + contracts/inputs
│   │   ├── api/                    # FastAPI routes, dependencies, RBAC guards
│   │   ├── core/                   # config, security, permissions, exceptions
│   │   ├── database/               # base, session, idempotent seed
│   │   ├── document_processing/    # PDF/DOCX/TXT, OCR, cleaning, clause split
│   │   ├── integrations/llm/       # mock + OpenAI providers, factory
│   │   ├── models/                 # ORM models and enums
│   │   ├── orchestration/          # workflow runner, registry, YAML builder
│   │   ├── repositories/           # filtered/sorted/enriched SQL access
│   │   ├── retrieval/              # citations, embeddings, policy retrieval
│   │   ├── schemas/                # Pydantic request/response contracts
│   │   ├── services/               # transactional use cases and approval gates
│   │   └── utils/                  # transparent rules and confidence bands
│   └── tests/                      # 24 pytest tests
├── apps/web/
│   ├── src/features/               # dashboard, regulations, obligations, policies,
│   │                               # controls, findings, action-plans, review, audit, settings
│   ├── src/components/             # shared UI, states, badges, drawers
│   ├── src/lib/                    # auth, API client, query cache, theme, utils
│   ├── tests/                      # 15 Vitest tests
│   └── tests/e2e/                  # 4 Playwright tests
├── packages/
│   ├── ai-contracts/               # shared Pydantic output contracts
│   ├── compliance-rules/           # advisory rules and thresholds
│   ├── shared-config/              # workflow.yaml + confidence.json
│   └── shared-types/               # shared TypeScript types
├── data/                           # synthetic regulations, policies, controls, inventory
├── docs/                           # architecture, API, demo workflow, this report
├── scripts/                        # local helper scripts
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 3. Implemented capabilities

| Capability | Implementation |
| --- | --- |
| Ingestion | PDF, DOCX and TXT upload plus URL ingestion; PyMuPDF extraction, Tesseract OCR fallback, text cleaning, metadata parsing, deduplication by SHA-256 |
| Clause store | Numbered clauses with source offsets; citations are generated only from persisted clause/document rows |
| Obligation extraction | Obligation type, responsible role, deadline/basis, evidence requirement, confidence, review flags |
| Policy & control mapping | Policy upload, CSV control import, embedding-backed retrieval, mapping status and rationale |
| Gap & risk analysis | Source-grounded gap drafts, severity/rationale/confidence, low-confidence routing to review |
| Action plans | Draft corrective actions with evidence requirements, owner, suggested/approved due dates, status transitions |
| Human review | Approve / reject / edit / request-reanalysis, immutable history, audit entries, owner/due-date changes |
| Citation gate | Approval blocked with HTTP `409 CITATION_UNVERIFIED` unless obligation text matches the stored clause verbatim after normalisation |
| Dashboard | Database-backed KPIs, severity/compliance/regulator charts, deadlines, recent activity, review queue |
| Policy Q&A | Retrieval-grounded answers with citations or explicit `insufficient_evidence`; no free-form legal conclusions |
| Workflow | Ten YAML-configured steps, persisted run/step state, retries, optional-step partial completion, resume |
| Security | bcrypt hashing, JWT, RBAC, Pydantic validation, CORS, env-only secrets, untrusted-document handling |
| Frontend | TanStack Query, React Hook Form + Zod, Recharts, sortable/filterable tables, drawers, light/dark/system themes |

---

## 4. Agent workflow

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
  → PENDING_HUMAN_REVIEW   ← explicit officer/admin decision required
```

Configuration lives in `packages/shared-config/workflow.yaml`; confidence bands come from `packages/shared-config/confidence.json` and environment overrides. `WorkflowRunner` persists status, attempts, input/output, and errors in `workflow_runs` / `workflow_step_runs`, commits the terminal status in a `finally` block, skips completed steps on resume, and supports `COMPLETED`, `PARTIAL`, and `FAILED` outcomes.

**Safety invariants**

- Agents and seeding never set `APPROVED`; only `ReviewService` can write approval state.
- Every finding carries a citation built from stored clause text; a mismatch blocks approval.
- Confidence scores are bounded to `[0, 1]` and express model uncertainty only.
- Audit entries record actor, entity, action, previous/new values, reason, and timestamp for material changes.

---

## 5. Schema summary

Alembic head: **`b6173084c7ef`** (revision chain `c33111010950_initial_schema.py` → `b6173084c7ef_finding_target_due_date.py`).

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

Key state fields: `processing_status`, `extraction_status`, `review_status`, `citation_status`, `mapping_status`, `severity`, `action status`. `VECTOR_BACKEND=python` computes cosine similarity from JSON vectors, so pgvector is optional; the Compose image supplies it when `VECTOR_BACKEND=pgvector`.

---

## 6. API surface

All routes are under `/api/v1`; interactive OpenAPI docs are at `http://localhost:8000/docs`. Full request/response and role details are in [`docs/api.md`](api.md).

```text
auth         GET /health, POST /auth/login, POST /auth/register, GET /auth/me
regulations  POST /upload, POST /url, GET /, GET /{id}, GET /{id}/clauses,
             POST /{id}/extract-obligations, POST /{id}/analyze
obligations  GET /, GET /{id}, GET /{id}/citations
policies     POST /upload, GET /, GET /{id}
controls     POST /import, GET /, GET /{id}
findings     POST /analyze, GET /, GET /{id}, PATCH /{id}
             (filters: severity, review_status, mapping_status, citation_status, regulator, search)
action-plans POST /generate, GET /, GET /{id}, PATCH /{id}
reviews      POST /{finding_id}/approve, /reject, /edit, /request-reanalysis;
             GET /{finding_id}/history
audit-logs   GET /, GET /{id}
dashboard    GET /summary, /severity-distribution, /compliance-status,
             /regulator-summary, /upcoming-deadlines, /recent-activity, /review-queue
qa           POST /ask
```

Error codes include `VALIDATION_ERROR` (422), `UNAUTHORIZED` (401), `FORBIDDEN` (403), `NOT_FOUND` (404), `CONFLICT` (409), `CITATION_UNVERIFIED` (409), `PROCESSING_ERROR` (422), `LLM_PROVIDER_ERROR` (502), and `INTERNAL_ERROR` (500).

---

## 7. Setup and operation

### Docker (intended deployment path — not executed on the verification machine)

```bash
cp .env.example .env          # set a long random JWT_SECRET
docker compose up --build
```

API: `http://localhost:8000/docs` · Web: `http://localhost:5173`. The API container runs migrations, seeds synthetic data, then starts Uvicorn.

### Local development (executed and verified here)

Prerequisites: Python 3.13, Node.js 22+, PostgreSQL 14+ (pgvector optional). The workspace `.venv` uses Python 3.13.5; the global Python 3.8.10 interpreter cannot run this codebase.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps\api\requirements.txt
Copy-Item .env.example .env
# set DATABASE_URL, JWT_SECRET, LLM_PROVIDER=mock

cd apps\api
python -m alembic upgrade head
python -m app.database.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd apps\web
npm install
npm run dev
```

To force a fresh demo database:

```powershell
& 'C:\Program Files\PostgreSQL\17\bin\psql.exe' -h localhost -U postgres -d regulens_ai `
  -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;'
cd apps\api
python -m alembic upgrade head
python -m app.database.seed
```

`python -m app.database.seed` is idempotent and recovers partial/failed seeded documents. Playwright's `webServer` starts Vite only — **start the API on port 8000 before running `npx playwright test`**. On a fresh machine, install the browser once with `npx playwright install chromium`.

### Demo credentials

| Role | Email | Password |
| --- | --- | --- |
| Compliance Officer | `officer@regulens.demo` | `DemoPass123!` |
| Control Owner | `owner@regulens.demo` | `DemoPass123!` |
| Viewer | `viewer@regulens.demo` | `DemoPass123!` |
| Admin | `admin@regulens.demo` | `DemoPass123!` |

Development-only. Rotate them and set a real `JWT_SECRET` before any non-local use.

---

## 8. Verification actually executed

All commands below were run on this machine with the workspace `.venv` Python 3.13.5, Node/npm, and local PostgreSQL 17.4 (`regulens_ai`).

| Check | Command | Result |
| --- | --- | --- |
| Backend tests | `python -m pytest -ra` from `apps/api` | **25 passed** in 39.12s (includes valid-login response regression) |
| Backend lint | `python -m ruff check app tests` from `apps/api` | **All checks passed** (exit 0) |
| Frontend typecheck | `npm run lint` / `npm run typecheck` from `apps/web` | **Passed**, no TypeScript errors |
| Frontend unit tests | `npm test -- --reporter=dot` from `apps/web` | **3 files, 15 tests passed** |
| Frontend production build | `npm run build` from `apps/web` | **Passed** — 2301 modules, assets emitted |
| Browser E2E | `npx playwright install chromium`, then `npx playwright test` with the API running | **5 passed** in 13.5s (login, invalid credentials, navigation, filters, approval) |
| Migration/seed | `alembic upgrade head` + `app.database.seed` after schema reset | **Passed**, head `b6173084c7ef`, 5 workflows / 50 steps created |
| Live API sweep | Uvicorn + authenticated requests to health, auth, all dashboard endpoints, regulations, obligations, policies, controls, findings, action plans, and audit logs | **Passed**, persisted data returned |
| Live review workflow | Approve pending findings, inspect review history and audit trail, change owner/due date, confirm viewer 403s, ask citation-backed Q&A, recalculate dashboard | **Passed**; reviewer name returned as `Aarav Mehta` |

**Final clean database state (after E2E mutation was reset):**

```text
users=4, regulatory_documents=5, regulatory_clauses=28, obligations=23,
internal_policies=11, controls=18, findings=23, action_items=23,
reviews=0, workflow_runs=5, workflow_step_runs=50, audit_logs=85

findings.review_status: PENDING=23
findings.citation_status: VERIFIED=23
action_items.status: PENDING_APPROVAL=23
workflow_runs.status: COMPLETED=5
workflow_step_runs.status: COMPLETED=50
```

Notes on non-gating observations:

- `python -m mypy app --ignore-missing-imports` reports SQLAlchemy string-relationship forward-reference false positives and one generic `type[ModelT].__table__` attribute complaint. Ruff (configured to ignore those model annotations) and the executed test suites are the gating checks.
- The Vite build emits a chunk-size warning for `assets/index-*.js` (~872 kB / ~242 kB gzipped). It is a warning, not a build failure.
- Docker Compose was **not executed** because Docker is unavailable on this machine; the Compose files are provided as the intended deployment path.
- `sentence_transformers` is unavailable locally, so deterministic hashing embeddings were used with `VECTOR_BACKEND=python`.

---

## 9. Defects found and fixed during verification

1. **Dashboard recent activity 500** — `DashboardService.recent_activity` consumed raw ORM rows from `AuditRepository.list`. Switched to `list_enriched` and added an all-dashboard-endpoints regression test.
2. **Missing `reviewer_name` in immediate review responses** — `ReviewService._complete` now returns a JSON-safe dict including the reviewer's name; approval/reject/edit tests assert it, and a live check returned `Aarav Mehta`.
3. **Workflow runs stuck as RUNNING** — `WorkflowRunner` now commits the terminal status in `finally`; the workflow test asserts persistence after `db.expire_all()`.
4. **Citation filter did nothing** — wired `citation_status` through the findings API/repository, mapped the UI's short `UNVERIFIED` label to the stored `CITATION_UNVERIFIED` value, updated both console filters, and added API plus browser regression tests.
5. **Approval form silently blocked by an empty severity option** — the review panel now treats the "Keep current" empty select value as "no override" before Zod validation; E2E approval passes.
6. **Presentation of unverified citations** — `StatusBadge` now renders the stored `CITATION_UNVERIFIED` token correctly.
7. **Seed/repository robustness (preserved pre-existing work)** — idempotent seed recovery, safe enriched-row projection excluding SQLAlchemy instrumentation, sort-column validation via `.keys()`, corrected action clause reference, and enriched action/finding detail payloads.
8. **Login showed `Request failed (500)`** — the frontend was running without the API process. Vite logged `http proxy error: /api/v1/auth/login → AggregateError [ECONNREFUSED]` and converted that into HTTP 500; there was no backend exception. The seeded officer account, bcrypt hash, schema, URL, payload, and auth endpoint were all verified correct. The fix was to start the API, document the two-process requirement and the symptom, and add a login-response backend test plus an invalid-credentials E2E test. No authentication shortcut was introduced: valid credentials return 200 with a token/user payload, invalid credentials return 401 `Invalid email or password`.

---

## 10. Security and compliance notes

- Secrets come from environment variables only; `.env.example` contains placeholders and no real keys. A repository scan found no hardcoded API keys or passwords.
- Passwords are bcrypt-hashed; JWTs are signed with `JWT_SECRET`.
- Viewers can read aggregate dashboards and permitted lists but cannot open detailed findings (verified 403).
- Public registration defaults to `VIEWER`; elevated roles require an officer/admin token.
- Uploaded documents are treated as untrusted content; Q&A answers only from approved internal sources.
- Approval is the only path to `APPROVED`; agents, ingestion, and seeding never set approval state.
- All synthetic regulatory/policy data is labelled as demo material in the UI and documentation.

---

## 11. Limitations and follow-ups

- The mock provider uses deterministic lexical rules; it demonstrates the pipeline but is not legal advice.
- No live regulator feed integration; `ENABLE_REGULATORY_MONITORING=false` by default.
- Redis is optional because workflow state is durable in PostgreSQL.
- Docker Compose and the pgvector backend remain unexecuted in this environment.
- The frontend bundle can be code-split to remove Vite's chunk-size warning.
- `mypy` would need schema-specific configuration or explicit relationship imports to become a clean gating check.

---

## 12. Sign-off

The MVP is functionally complete for the stated demo scope: the application starts, the seeded dataset is coherent, every dashboard and list endpoint returns persisted data, the ten-step workflow runs and persists its state, citation-gated human approval works end to end, RBAC boundaries hold, and all executed test suites pass. The demo database was deliberately returned to the clean seed state after browser testing so the delivered environment opens in a reproducible condition.
