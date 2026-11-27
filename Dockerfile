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

# Copy the local contract package before dependency installation so the
# editable requirement resolves inside the container as well as locally.
COPY packages /app/packages
COPY apps/api/requirements.txt /app/requirements.txt
RUN sed -i 's|-e ../../packages/ai-contracts|-e /app/packages/ai-contracts|' /app/requirements.txt \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY apps/api /app/apps/api
COPY data /app/data
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh && mkdir -p /app/uploads

WORKDIR /app/apps/api
EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
