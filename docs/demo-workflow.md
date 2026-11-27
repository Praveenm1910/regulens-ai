# Demo workflow

All content in this demo is synthetic. The disclaimer is embedded in generated findings and answers:

> SYNTHETIC DEMO DATA – NOT AN OFFICIAL REGULATORY INTERPRETATION

## Accounts

| Role | Email | Password | What it can do |
| --- | --- | --- | --- |
| Compliance Officer | `officer@regulens.demo` | `DemoPass123!` | Ingest, analyse, review, approve |
| Control Owner | `owner@regulens.demo` | `DemoPass123!` | Update assigned action items |
| Viewer | `viewer@regulens.demo` | `DemoPass123!` | Dashboards and lists; no finding detail or approval |
| Admin | `admin@regulens.demo` | `DemoPass123!` | Review plus account administration |

These passwords are development-only. Change them and `JWT_SECRET` before any non-local deployment.

## Reproduce from a clean database

From `apps/api`:

```powershell
$psql = 'C:\Program Files\PostgreSQL\17\bin\psql.exe'
& $psql -h localhost -U postgres -d regulens_ai -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;'
& 'C:\Users\admin\regulens-ai\.venv\Scripts\python.exe' -m alembic upgrade head
& 'C:\Users\admin\regulens-ai\.venv\Scripts\python.exe' -m app.database.seed
& 'C:\Users\admin\regulens-ai\.venv\Scripts\python.exe' -m uvicorn app.main:app --reload
```

Expected seeded state after a clean run:

| Entity | Count |
| --- | ---: |
| Regulatory documents | 5 |
| Clauses | 28 |
| Obligations | 23 |
| Approved internal policy sections | 11 |
| Controls | 18 |
| Findings (all pending) | 23 |
| Action drafts | 23 |
| Users | 4 |
| Workflow runs / step runs (all completed) | 5 / 50 |

The seed is idempotent: rerunning it does not duplicate documents, findings or actions, and it reprocesses a document left in `FAILED` state.

## End-to-end officer workflow in the UI

1. Sign in as `officer@regulens.demo` / `DemoPass123!`.
2. **Dashboard** – confirm KPI cards, severity/coverage charts, review queue and Ask Copilot.
3. **Regulations** – open a source document, inspect clauses, then click **Analyse**. The workflow result shows step statuses and a `PENDING_HUMAN_REVIEW` state.
4. **Obligations** – open an obligation and verify that its citation quote matches the stored clause.
5. **Findings** – filter by severity or citation status. Open a finding to see obligation text, rationale, mapped policy/control, citation, review history and related actions.
6. **Action Plans** – drafts are `PENDING_APPROVAL`; assign an owner, due date and evidence as needed.
7. **Review Queue** – an officer/admin approves or rejects. Approval is disabled for `CITATION_UNVERIFIED` findings. On approval, related draft actions become `APPROVED`.
8. **Audit Logs** – verify entries such as `FINDING_CREATED`, `ACTION_DRAFT_GENERATED`, `REVIEW_APPROVED` and `ACTION_UPDATED` with actor and reason.

No agent, seed operation or API call other than an explicit officer/admin review endpoint can set `APPROVED`.

## API smoke path

The equivalent API path is:

```text
POST /auth/login
GET  /dashboard/summary
GET  /findings?page=1&page_size=5
GET  /findings/{id}
POST /reviews/{id}/approve          (officer token only)
GET  /reviews/{id}/history
GET  /audit-logs?sort_by=timestamp
POST /qa/ask
```

A viewer token receiving `403 FORBIDDEN` from `/reviews/{id}/approve` is the expected RBAC result.
