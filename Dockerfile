FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=10000
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV PERCHANCE_HEADLESS=1
ENV PERCHANCE_PROFILE_DIR=/tmp/perchance_chrome
ENV PRINCESS_PAGE_ENABLED=1
ENV STUDIO_QUEUE_BACKEND=postgres
ENV STUDIO_INLINE_WORKERS=0
ENV STUDIO_MAX_CONCURRENT_JOBS=100
# Web enqueues only; percfectstudios-workers service runs studio_worker.py.
# Set XAI_API_KEYS on Render (comma-separated) — one key per worker slot (up to 100).

# gthread: HTTP only — generation runs on worker fleet
CMD gunicorn app:app --bind 0.0.0.0:${PORT} -k gthread --workers 1 --threads 12 --timeout 1200