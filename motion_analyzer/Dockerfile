# Percfect Motion Analyzer v2
# Optimized for Render.com free/pro plan
FROM python:3.11-slim

WORKDIR /app

# System deps for OpenCV + MediaPipe
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY percfect_motion_analyzer_v2.py .

# Render expects the service to listen on $PORT
ENV PORT=10000
EXPOSE 10000

# Use uvicorn with proper worker settings for video processing
CMD ["uvicorn", "percfect_motion_analyzer_v2:app", "--host", "0.0.0.0", "--port", "10000", "--workers", "1", "--timeout-keep-alive", "120"]
