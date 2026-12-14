FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TIMEOUT=5 \
    SITES_FILE=/app/sites.txt \
    RESULTS_FILE=/app/results/history.json \
    STATE_FILE=/app/results/state.json \
    SITE_DIR=/app/site

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY check.py alerts.py build_page.py sites.txt ./
RUN mkdir -p /app/results /app/site && \
    useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["python", "check.py"]
