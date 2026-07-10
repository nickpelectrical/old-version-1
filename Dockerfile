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
ENV STUDIO_MAX_CONCURRENT_JOBS=5
# Set XAI_API_KEYS on Render (comma-separated) — one key per concurrent slot (max 5).

# gthread: one process, many HTTP threads + up to 5 parallel xAI jobs (studio_jobs semaphore)
CMD gunicorn app:app --bind 0.0.0.0:${PORT} -k gthread --workers 1 --threads 12 --timeout 1200