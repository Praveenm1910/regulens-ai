# API reference – `/api/v1`

Base URL in local dev: `http://localhost:8000/api/v1`. Interactive docs: `http://localhost:8000/docs`.

Except for `POST /auth/login` and `GET /health`, all endpoints require `Authorization: Bearer <jwt>`. Paginated endpoints accept `page`, `page_size` (1–200), `sort_by`, `sort_order`. Error responses use `{"detail", "code", "details"}`.

## Auth

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| `GET` | `/health` | public | Status, environment, LLM provider, demo flag |
| `POST` | `/auth/login` | public | Body `{email, password}` → token + user |
| `POST` | `/auth/register` | officer/admin | Viewer self-role allowed with auth; elevated roles restricted |
| `GET` | `/auth/me` | any active user | Current user profile |

## Regulation ingestion & analysis

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| `POST` | `/regulations/upload` | officer/admin | Multipart `file`; optional regulator/title/circular metadata |
| `POST` | `/regulations/url` | officer/admin | Fetch and ingest a remote document (untrusted content) |
| `GET` | `/regulations` | any | Search/filter/paginate documents |
| `GET` | `/regulations/{id}` | any | Document detail |
| `GET` | `/regulations/{id}/clauses` | any | Stored clauses with offsets |
| `POST` | `/regulations/{id}/extract-obligations` | officer/admin | Re-run obligation extraction (`force`) |
| `POST` | `/regulations/{id}/analyze` | officer/admin | Full workflow; body `{obligation_ids?, create_actions?}` |

## Obligations, policies and controls

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| `GET` | `/obligations` | any | Filter by regulator, type, review status, search |
| `GET` | `/obligations/{id}` | any | Obligation detail |
| `GET` | `/obligations/{id}/citations` | any | Citation built only from stored clause/document |
| `POST` | `/policies/upload` | officer/admin | Multipart policy document |
| `GET` | `/policies` | any | Approved internal policies |
| `GET` | `/policies/{id}` | any | Policy detail |
| `POST` | `/controls/import` | officer/admin | Multipart CSV control register |
| `GET` | `/controls` | any | Control register with owner name |
| `GET` | `/controls/{id}` | any | Control detail |

## Findings and action plans

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| `POST` | `/findings/analyze` | officer/admin | Body `{document_id, obligation_ids?, create_actions?}` |
| `GET` | `/findings` | officer+ | Filter by severity, review/citation status, regulator, search; viewers see aggregates only |
| `GET` | `/findings/{id}` | officer+ | Detail with citations, review history and actions |
| `PATCH` | `/findings/{id}` | officer/admin | Officer edit with reason |
| `POST` | `/action-plans/generate` | officer/admin | Body `{finding_ids?, document_id?}`; drafts only |
| `GET` | `/action-plans` | any | Filter by status, priority, owner, overdue |
| `GET` | `/action-plans/{id}` | any | Action detail |
| `PATCH` | `/action-plans/{id}` | officer/admin or assigned owner | Assignment/status/evidence updates; approval restricted to reviewers and citation-gated |

## Human review

| Method | Path | Roles | Notes |
| --- | --- | --- | --- |
| `POST` | `/reviews/{finding_id}/approve` | officer/admin | Blocks with `409 CITATION_UNVERIFIED` when citation is not verified |
| `POST` | `/reviews/{finding_id}/reject` | officer/admin | Requires reason/comment; also citation-gated |
| `POST` | `/reviews/{finding_id}/edit` | officer/admin | Records before/after values |
| `POST` | `/reviews/{finding_id}/request-reanalysis` | officer/admin | Sets `NEEDS_REANALYSIS` |
| `GET` | `/reviews/{finding_id}/history` | any | Review decisions for a finding |

Approval is the **only** path to `APPROVED`. Agents, ingestion and seed never set an approved state.

## Dashboard, audit and QA

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/dashboard/summary` | KPI counts from persisted records |
| `GET` | `/dashboard/severity-distribution` | Finding counts by severity |
| `GET` | `/dashboard/compliance-status` | Coverage status counts |
| `GET` | `/dashboard/regulator-summary` | Documents/obligations/findings by regulator |
| `GET` | `/dashboard/upcoming-deadlines` | Obligation and action deadlines within 90 days |
| `GET` | `/dashboard/recent-activity` | Latest audit log entries |
| `GET` | `/dashboard/review-queue` | Pending / unverified / reanalysis findings |
| `GET` | `/audit-logs` | Filter by entity, action, user, date range, search; sortable |
| `GET` | `/audit-logs/{id}` | Single audit entry |
| `POST` | `/qa/ask` | Body `{question}`; answers only from approved internal sources, with citations or `insufficient_evidence` |

## Validation and error codes

| Code | HTTP | Meaning |
| --- | --- | --- |
| `VALIDATION_ERROR` | 422 | Pydantic/request validation failed |
| `UNAUTHORIZED` | 401 | Missing, invalid or expired JWT |
| `FORBIDDEN` | 403 | Role not permitted |
| `NOT_FOUND` | 404 | Entity does not exist |
| `CONFLICT` | 409 | Duplicate email/entity conflict |
| `CITATION_UNVERIFIED` | 409 | Approval blocked until citation is corrected |
| `PROCESSING_ERROR` | 422 | Document/workflow processing failed |
| `LLM_PROVIDER_ERROR` | 502 | Provider failure or invalid structured output |
| `INTERNAL_ERROR` | 500 | Unexpected error (details logged server-side) |
