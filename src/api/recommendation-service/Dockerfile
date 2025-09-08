FROM python:3.11-slim

RUN groupadd -r recservice && useradd -r -g recservice recservice

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=recservice:recservice app.py .

USER recservice

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5003/health')" || exit 1

EXPOSE 5003

CMD ["python", "app.py"]
