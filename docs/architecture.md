# ReguLens AI – Architecture

> **SYNTHETIC DEMO DATA – NOT AN OFFICIAL REGULATORY INTERPRETATION.** All AI output is advisory and requires a qualified compliance officer's review. Nothing is approved automatically.

## 1. System shape

```text
Browser (React/TS/Vite)
  │  JWT in localStorage, TanStack Query cache
  ▼
FastAPI /api/v1
  │  Pydantic validation → RBAC → services → repositories
  ▼
PostgreSQL (SQLAlchemy + Alembic)
  │  documents, clauses, obligations, policies, controls, findings,
  │  actions, reviews, audit logs, workflow runs/steps, embeddings
  ▼
Provider-neutral LLM boundary
  ├── MockLLMProvider (offline, deterministic, source-grounded)
  └── OpenAIProvider (configurable structured-output path)
  ▼
Retrieval & citation verification
  └── Sentence Transformers when available, deterministic hashing fallback
```

The frontend never computes compliance conclusions. It only renders persisted API data. The backend never approves findings or actions directly from an agent result; approval is a separate authenticated human decision.

## 2. Backend layers

| Layer | Responsibility | Key modules |
| --- | --- | --- |
| API | Routing, auth/RBAC dependencies, pagination, request/response schemas | `apps/api/app/api`, `app/schemas`, `app/api/deps.py` |
| Services | Use cases, approval gates, audit logging, transactional boundaries | `app/services/*` |
| Agents | Provider-neutral structured tasks with safety prompt and validation | `app/agents/*`, `packages/ai-contracts` |
| Orchestration | Configurable workflow, persisted run/step state, retries, resume | `app/orchestration/*`, `packages/shared-config/workflow.yaml` |
| Retrieval | Policy/control ranking, citation construction and verbatim verification | `app/retrieval/*` |
| Document processing | PDF/DOCX/TXT extraction, OCR fallback, cleaning, clause splitting with offsets | `app/document_processing/*` |
| Repositories | All SQL access, shared filtering/sorting and JSON-safe projections | `app/repositories/*` |
| Models | SQLAlchemy ORM and enums | `app/models/*` |

Cross-cutting guarantees:

- **Untrusted input:** uploaded documents, URLs, policy text and questions are treated as data, never instructions (`SAFETY_PREFIX`).
- **Validation:** every provider output must validate against a Pydantic contract from `ai-contracts` before persistence.
- **Citation gate:** an obligation citation is verified by comparing its text to the stored clause using `normalise_for_comparison`. A mismatch sets `CITATION_UNVERIFIED` and blocks approve/reject/edit.
- **Confidence:** scores are clamped to 0–1. Thresholds come from `.env` and `packages/shared-config/confidence.json`. Low-confidence items are labelled for review, never auto-approved.
- **Audit:** finding creation, updates, action drafts/updates and every review decision append an `AuditLog` row with actor, previous/new values and reason.
- **Failure handling:** workflow steps record status, attempts, input/output and errors. `continue_on_failure` allows partial completion; completed steps are skipped on resume.

## 3. Agent workflow

`POST /api/v1/regulations/{id}/analyze` and `POST /api/v1/findings/analyze` call `WorkflowService.run_analysis`, which builds this YAML-driven pipeline:

| # | Step | Purpose | Output persisted |
| --- | --- | --- | --- |
| 1 | `document_ingestion` | Extract text/PDF/OCR, metadata, processing status | `regulatory_documents` |
| 2 | `clause_extraction` | Split into numbered clauses with source offsets | `regulatory_clauses` |
| 3 | `obligation_extraction` | Extract obligation sentences with type, role, deadline, evidence, confidence | `obligations` |
| 4 | `policy_retrieval` | Rank approved policies and controls against obligation text | workflow step output |
| 5 | `control_mapping` | Map obligation → policy/control with status + rationale | workflow step output |
| 6 | `gap_analysis` | Create source-grounded gap drafts | `findings` (`PENDING`) |
| 7 | `risk_assessment` | Advisory severity and rationale | updates `findings.severity` |
| 8 | `action_plan_generation` | Draft corrective actions with owner/evidence | `action_items` (`PENDING_APPROVAL`) |
| 9 | `citation_verification` | Verify quotes against stored clauses | `citation_status`, `review_status` |
| 10 | `human_review` | Explicit gate state | workflow output `PENDING_HUMAN_REVIEW` |

`human_review` does **not** call an approval service. A compliance officer/admin must call `/reviews/{finding_id}/approve`, `/reject`, `/edit`, or `/request-reanalysis`. Approval also promotes related draft actions to `APPROVED` and records the approver.

Retry and resume semantics live in `WorkflowRunner`:

- every attempt writes a `workflow_step_runs` row with `attempts`, `status`, `output_data`, `error`;
- a failed non-optional step stops the run as `FAILED`; optional failures produce `PARTIAL`;
- `resume_run_id` reuses the run and skips `COMPLETED`/`SKIPPED` steps;
- `input_data` and `output_data` snapshots are persisted on `workflow_runs`.

## 4. Database schema

Alembic revisions: `c33111010950_initial_schema.py` → `b6173084c7ef_finding_target_due_date.py`.

| Table | Key columns / relationships | Purpose |
| --- | --- | --- |
| `users` | `id`, `email` unique, `password_hash`, `role`, `is_active`, `department` | JWT auth and RBAC |
| `regulatory_documents` | `regulator`, `document_title`, `circular_number`, `document_hash` unique, `processing_status`, `extraction_error`, `file_path`, dates | Ingested source documents |
| `regulatory_clauses` | `document_id` FK, `clause_number`, `clause_text`, `page_number`, `source_start_offset`, `source_end_offset`; unique `(document_id, clause_number)` | Verbatim clause store and citation anchor |
| `obligations` | `clause_id` FK, `obligation_text`, `obligation_type`, `responsible_role`, `explicit_deadline`, `deadline_basis`, `confidence_score`, `review_status`, `citation_status` | Extracted duties |
| `internal_policies` | `policy_name`, `policy_content`, `policy_version`, `department`, `approval_status`, `effective_date`, `source_path` | Approved internal policy corpus |
| `controls` | `control_id`, `control_name`, `description`, `owner_id` FK, `implementation_status`, `evidence_reference`, `last_tested` | Control register |
| `findings` | `obligation_id` FK, `policy_id`/`control_id` FK, `gap_description`, `gap_type`, `mapping_status`, `severity`, `confidence_score`, `review_status`, `citation_status`, `target_due_date` | Compliance gaps awaiting review |
| `action_items` | `finding_id` FK, `assigned_owner_id` FK, `approved_by_id` FK, `title`, `task_description`, `priority`, `status`, `suggested_due_date`, `approved_due_date`, `completion_evidence` | Corrective actions |
| `reviews` | `finding_id`, `reviewer_id`, `decision`, `comments`, `previous_values`, `updated_values`, `reviewed_at` | Immutable decision trail |
| `audit_logs` | `user_id`, `entity_type`, `entity_id`, `action`, `previous_value`, `new_value`, `reason`, `timestamp` | Full audit trail |
| `workflow_runs` | `document_id`, `workflow_name`, `status`, `current_step`, `input_data`, `output_data`, `error`, timestamps | Durable run state |
| `workflow_step_runs` | `run_id` FK, `step_name`, `status`, `attempts`, `input_data`, `output_data`, `error`, timestamps | Per-step retry/recovery state |
| `embeddings` | `entity_type`, `entity_id`, `model`, `content`, `vector` JSON; unique lookup index | Portable vector store; optional pgvector path |

`VECTOR_BACKEND=python` uses cosine similarity over stored JSON vectors. Setting `VECTOR_BACKEND=pgvector` enables the optional PostgreSQL vector path when the extension is installed. The local development database used for verification did not have pgvector installed, so the portable path was used.

## 5. Seed data

`python -m app.database.seed` is idempotent:

- creates 4 demo users with hashed passwords;
- ingests 5 synthetic regulations (including a generated PDF) and extracts clauses/obligations;
- imports 11 policy sections and 18 controls from `data/`;
- runs the workflow once per document when no findings exist for it;
- recovers documents previously left in `FAILED` state.

All generated content carries the synthetic-data disclaimer. No real regulator text or internal confidential policy is included.

## 6. Security posture

- Passwords hashed with bcrypt; JWT HS256 with configurable secret and expiry.
- RBAC: `VIEWER` sees aggregates only; `CONTROL_OWNER` may update assigned actions; `ADMIN`/`COMPLIANCE_OFFICER` may review and approve.
- CORS restricted to configured origins; unhandled exceptions return a generic 500 while logging details server-side.
- Upload size/type validation and unique document hashes avoid duplicate ingestion.
- Secrets are read from environment/`.env`, never committed. `.env.example` is the template.
- The demo JWT secret and demo passwords are development-only and documented as such.
