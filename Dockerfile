FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy
WORKDIR /app

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=10000
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV PERCHANCE_HEADLESS=1
ENV PERCHANCE_PROFILE_DIR=/tmp/perchance_chrome
ENV PRINCESS_PAGE_ENABLED=1
ENV STUDIO_QUEUE_BACKEND=storage
ENV STUDIO_INLINE_WORKERS=1
ENV STUDIO_MAX_CONCURRENT_JOBS=15
# One xAI key per slot — set XAI_API_KEYS on Render (comma-separated, 15 keys for 15 parallel ops).

# gthread: HTTP + up to 15 parallel inline generation jobs
CMD gunicorn app:app --bind 0.0.0.0:${PORT} -k gthread --workers 1 --threads 24 --timeout 1200