#!/bin/sh
set -e

echo "=========================================================="
echo " Starting ReguLens AI Container"
echo " Environment: ${APP_ENV:-production}"
echo "=========================================================="

# Wait for PostgreSQL database to accept connections
echo "[0/3] Checking database connectivity..."
MAX_RETRIES=20
RETRY_COUNT=0
until python -c "from app.database.session import engine; from sqlalchemy import text; engine.connect().execute(text('SELECT 1'))" > /dev/null 2>&1; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ "$RETRY_COUNT" -ge "$MAX_RETRIES" ]; then
        echo "Database connectivity check reached retry limit ($MAX_RETRIES). Proceeding to migrations..."
        break
    fi
    echo "Waiting for database to be ready ($RETRY_COUNT/$MAX_RETRIES)..."
    sleep 2
done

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
