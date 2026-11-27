# Render 24/7 Deployment Guide — ReguLens AI

This guide explains how to deploy **ReguLens AI** to [Render](https://render.com) using the included Infrastructure-as-Code blueprint (`render.yaml`) and keep the application **active and responsive 24/7** without entering idle sleep.

---

## 1. System Architecture on Render

```text
  [ User Browser ]
         │
         ▼ (Single-Origin, Zero-CORS Access)
  [ Render Web Service: regulens-api ] (Unified Docker Container: Node 22 + Python 3.13)
         │  ├── React 18 / Vite Frontend (Served directly with SPA routing)
         │  ├── FastAPI /api/v1 Endpoints & Swagger /docs
         │  ├── Real-Time Server-Sent Events (/api/v1/realtime/stream)
         │  ├── Automatic DB Connectivity Wait & Migrations (alembic upgrade head)
         │  ├── Synthetic Compliance Data Seeding (python -m app.database.seed)
         │  ├── Tesseract OCR + PyMuPDF Regulatory Ingestion
         │  └── In-App 24/7 Keep-Alive Service (Background self-pings every 10 mins)
         │
         ▼
  [ Render PostgreSQL: regulens-db ] (Managed PostgreSQL 16+)
         └── Auto-normalized connection string (postgresql+psycopg://)
```

> **Why Unified Deployment Eliminates "Failed to fetch":**
> By building the frontend directly into the container and serving it alongside FastAPI, requests to `/api/v1/auth/login` are **same-origin**. There are zero CORS complications, zero build-time environment variable race conditions, and zero network hops. Everything works seamlessly on `https://regulens-api.onrender.com`.

---

## 2. One-Click Blueprint Deployment (Recommended)

Render Blueprints provision all required services, environment variables, secrets, and database links automatically from [`render.yaml`](../render.yaml).

### Step-by-Step Instructions:

1. **Push to GitHub / GitLab:**
   Ensure your changes are committed and pushed to your repository.

2. **Connect to Render:**
   - Log into your [Render Dashboard](https://dashboard.render.com).
   - In the top navigation, click **New +** and select **Blueprint**.

3. **Select Your Repository:**
   - Connect and choose your `regulens-ai` repository.
   - Render will detect `render.yaml` and display the three resources to be created:
     - `regulens-db` (PostgreSQL Database)
     - `regulens-api` (Docker Web Service)
     - `regulens-web` (Static Site)

4. **Review Configuration & Deploy:**
   - Click **Apply**.
   - Render automatically:
     - Creates the PostgreSQL database.
     - Builds the Docker container for the backend API.
     - Runs database migrations (`alembic upgrade head`).
     - Seeds synthetic regulations, policies, and controls.
     - Builds the React frontend and deploys it to Render's global CDN.
     - Injects all environment variables (`DATABASE_URL`, `JWT_SECRET`, etc.).

---

## 3. How the 24/7 Keep-Alive Works (Preventing Spin-Down)

> **Render Free Tier Policy:** Render spins down free web services to 0 instances after **15 minutes** of no incoming HTTP requests. The next visit takes ~50 seconds ("cold start").

ReguLens AI incorporates a **multi-tiered keep-alive system** that guarantees 24/7 availability:

### Layer 1: Built-in Asynchronous In-App Pinger (Zero Config)
- **Module:** `apps/api/app/core/keep_alive.py`
- When deployed on Render (`RENDER=true` or `KEEP_ALIVE_ENABLED=true`), the FastAPI server launches an internal background worker.
- Every **10 minutes** (configured via `KEEP_ALIVE_INTERVAL_SECONDS=600`), it issues an HTTP GET to its own public URL (`https://regulens-api.onrender.com/healthz`).
- Because this request traverses Render's public edge router, Render logs incoming HTTP traffic and **resets the 15-minute inactivity timer**, keeping the service awake.

### Layer 2: Free GitHub Actions Keep-Alive Schedule (External Redundancy)
- **Workflow:** [`.github/workflows/keep-alive.yml`](../.github/workflows/keep-alive.yml)
- A GitHub Actions cron job triggers every **10 minutes** (`*/10 * * * *`).
- Sends a `curl` request to your Render endpoint from GitHub's servers.
- **Setup:**
  1. Go to your GitHub Repository -> **Settings** -> **Secrets and variables** -> **Actions**.
  2. Add repository secret `RENDER_API_URL` with your Render backend URL (e.g. `https://regulens-api.onrender.com`).
  3. GitHub Actions will now automatically keep your instance warm 24/7 at no cost.

### Layer 3: Free External Uptime Monitor (Optional 60-Second Setup)
For additional monitoring and alert notifications if an outage occurs:
1. Create a free account at [UptimeRobot](https://uptimerobot.com) or [cron-job.org](https://cron-job.org).
2. Add a new monitor:
   - **Monitor Type:** `HTTP(s)`
   - **Friendly Name:** `ReguLens AI Backend`
   - **URL:** `https://regulens-api.onrender.com/healthz`
   - **Monitoring Interval:** `5 minutes` or `10 minutes`
3. Save the monitor. This continuously pings Render and sends you an email alert if downtime occurs.

### Layer 4: Dedicated Zero-Sleep Instance (Paid Plan)
If you want guaranteed compute with zero shared-tier limits:
- In `render.yaml`, change `plan: free` to `plan: starter` ($7/month) on `regulens-api`.
- Paid instances never spin down under any circumstances.

---

## 4. Key Configurations Handled Automatically

| Challenge on Render | How ReguLens AI Resolves It |
|---|---|
| **SQLAlchemy 2.0 Dialect** | Render injects `postgres://` or `postgresql://`. ReguLens AI's `Settings.normalize_database_url` automatically converts this to `postgresql+psycopg://` before engine creation. |
| **Dynamic Port Binding** | Render assigns dynamic ports via `$PORT` (e.g. 10000). The container entrypoint `docker-entrypoint.sh` binds to `${PORT:-8000}`. |
| **Migrations & Data Seeding** | `docker-entrypoint.sh` runs `alembic upgrade head` and `python -m app.database.seed` on container boot, ensuring the database is always ready. |
| **CORS with Credentials** | Handled via safe regex matching in `apps/api/app/main.py`, allowing requests from `*.onrender.com` without throwing Starlette CORS credential errors. |
| **API URL Auto-Resolution** | `apps/web/src/lib/api.ts` checks `VITE_API_BASE_URL` and formats protocols and `/api/v1` path suffixes automatically. |
| **OCR Dependencies** | PyMuPDF and Tesseract OCR binaries are compiled inside the Docker image (`libpq5`, `tesseract-ocr`), avoiding missing library errors. |

---

## 5. Demo Credentials

Once deployed, log into your web frontend at `https://regulens-web.onrender.com`:

| Role | Email | Password | Permissions |
|---|---|---|---|
| **Compliance Officer** | `officer@regulens.demo` | `DemoPass123!` | Full ingestion, analysis, and finding approval |
| **Control Owner** | `owner@regulens.demo` | `DemoPass123!` | View and update assigned corrective actions |
| **Viewer** | `viewer@regulens.demo` | `DemoPass123!` | Read-only dashboards and permitted lists |
| **Admin** | `admin@regulens.demo` | `DemoPass123!` | Review findings + manage system settings |

---

## 6. Verification Checklist After Deployment

- [ ] Visit `https://regulens-api.onrender.com/healthz` -> Should return `{"status": "ok", "service": "regulens-api"}`.
- [ ] Visit `https://regulens-api.onrender.com/docs` -> FastAPI interactive OpenAPI docs load.
- [ ] Visit `https://regulens-web.onrender.com` -> React login screen renders.
- [ ] Sign in as `officer@regulens.demo` / `DemoPass123!` -> Dashboard loads with KPIs and seed data.
- [ ] Check logs in Render Dashboard for `regulens-api`:
  ```text
  [1/3] Running database migrations (alembic upgrade head)... Migrations applied successfully.
  [2/3] Seeding initial compliance data... Database seeding check completed.
  [3/3] Launching Uvicorn on 0.0.0.0:10000...
  Keep-alive active. Pinging every 600s: https://regulens-api.onrender.com
  ```
