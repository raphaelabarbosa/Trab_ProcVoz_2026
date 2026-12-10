FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

FROM base AS test

RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY database ./database
COPY frontend ./frontend
COPY tests ./tests

# Banco descartável: o smoke test precisa da conta demo e não toca no banco real.
ENV BOOKCLUB_DB_PATH=/tmp/test-library.db \
    BOOKCLUB_SEED_DEMO=1

CMD ["sh", "-c", "python -m pytest -q && node --test tests/test_*.mjs"]

FROM base AS app

ENV BOOKCLUB_DB_PATH=/data/library.db

RUN pip install --no-cache-dir fastapi==0.116.1 "uvicorn[standard]==0.35.0" "httpx>=0.27,<1.0" tzdata

COPY backend ./backend
COPY database ./database
COPY frontend ./frontend

RUN useradd --system --uid 10001 bookclub \
    && mkdir /data \
    && chown bookclub /data
USER bookclub

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
