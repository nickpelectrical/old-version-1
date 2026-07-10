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

CMD gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --timeout 1200