FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BOOKCLUB_DB_PATH=/data/library.db

WORKDIR /app

RUN pip install --no-cache-dir fastapi==0.116.1 "uvicorn[standard]==0.35.0" "httpx>=0.27,<1.0"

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
