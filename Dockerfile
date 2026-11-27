# =============================================================
# Stage 1: Build React 18 / TypeScript / Vite Frontend
# =============================================================
FROM node:22-alpine AS frontend-builder

WORKDIR /web
COPY apps/web/package*.json ./
RUN npm install

COPY apps/web/ ./
RUN npm run build

# =============================================================
# Stage 2: Production Python Backend & Fullstack Server
# =============================================================
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    tesseract-ocr \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the local contract package before dependency installation
COPY packages /app/packages
COPY apps/api/requirements.txt /app/requirements.txt
RUN sed -i 's|-e ../../packages/ai-contracts|-e /app/packages/ai-contracts|' /app/requirements.txt \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY apps/api /app/apps/api
COPY data /app/data
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh && mkdir -p /app/uploads

# Copy built frontend assets into the container for unified single-service serving
COPY --from=frontend-builder /web/dist /app/apps/web/dist

WORKDIR /app/apps/api
EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
