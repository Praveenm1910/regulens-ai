#!/bin/sh
set -e

echo "=========================================================="
echo " Starting ReguLens AI Container"
echo " Environment: ${APP_ENV:-production}"
echo "=========================================================="

# Run database migrations
echo "[1/3] Running database migrations (alembic upgrade head)..."
if alembic upgrade head; then
    echo "Migrations applied successfully."
else
    echo "Warning: Database migrations encountered an issue. Check DATABASE_URL connection string."
fi

# Run idempotent data seeding
echo "[2/3] Seeding initial compliance data (documents, policies, controls)..."
if python -m app.database.seed; then
    echo "Database seeding check completed."
else
    echo "Warning: Database seeding encountered an issue or was already completed."
fi

# Bind to PORT if set by Render or cloud host, default to 8000
TARGET_PORT="${PORT:-8000}"
echo "[3/3] Launching Uvicorn on 0.0.0.0:${TARGET_PORT}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${TARGET_PORT}"
