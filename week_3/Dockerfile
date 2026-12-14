FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TIMEOUT=5 \
    SITES_FILE=/app/sites.txt \
    RESULTS_FILE=/app/results/history.json

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY check.py sites.txt ./
RUN mkdir -p /app/results && \
    useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["python", "check.py"]
