FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy
WORKDIR /app
COPY requirements.txt .
ENV PLAYWRIGHT_BROWSERS_PATH=0
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install chromium
COPY . .
ENV PORT=10000
CMD gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --timeout 300
