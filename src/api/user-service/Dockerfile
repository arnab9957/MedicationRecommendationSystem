FROM python:3.11-slim

RUN groupadd -r userservice && useradd -r -g userservice userservice

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=userservice:userservice app.py .

USER userservice

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5002/health')" || exit 1

EXPOSE 5002

CMD ["python", "app.py"]
