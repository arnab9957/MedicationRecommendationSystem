FROM python:3.11-slim

RUN groupadd -r monitor && useradd -r -g monitor monitor

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY services/monitoring-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy MLOps modules
COPY --chown=monitor:monitor mlops/ ./mlops/
COPY --chown=monitor:monitor database/ ./database/

# Copy monitoring service
COPY --chown=monitor:monitor services/monitoring-service/app.py .

# Create MLflow directory
RUN mkdir -p /app/mlruns && chown monitor:monitor /app/mlruns

USER monitor

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5004/health')" || exit 1

EXPOSE 5004

CMD ["python", "app.py"]
