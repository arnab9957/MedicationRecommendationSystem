FROM python:3.11-slim

RUN groupadd -r mluser && useradd -r -g mluser mluser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=mluser:mluser app.py .

USER mluser

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5001/health')" || exit 1

EXPOSE 5001

CMD ["python", "app.py"]
