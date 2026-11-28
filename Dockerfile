FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY prompts ./prompts
COPY config ./config
# Processed catalog only — keep raw CSV / HF blobs out via .dockerignore
COPY data ./data

RUN pip install --no-cache-dir -e .

ENV PYTHONUNBUFFERED=1
ENV SERVE_SPA=false
ENV DATASET_CACHE_DIR=data/cache

CMD uvicorn app.api:app --host 0.0.0.0 --port $PORT --app-dir src
