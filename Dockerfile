FROM python:3.11-slim
WORKDIR /app

# Chromium + libs for headless Playwright on Render
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates fonts-liberation libasound2 libatk-bridge2.0-0 libatk1.0-0 \
    libcups2 libdbus-1-3 libdrm2 libgbm1 libgtk-3-0 libnspr4 libnss3 libx11-xcb1 \
    libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libxss1 libxtst6 xdg-utils \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install chromium

COPY . .

ENV PORT=10000
ENV PLAYWRIGHT_BROWSERS_PATH=0
ENV PERCHANCE_HEADLESS=1
ENV PERCHANCE_PROFILE_DIR=/tmp/perchance_chrome
ENV PRINCESS_PAGE_ENABLED=1

CMD gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --timeout 1200