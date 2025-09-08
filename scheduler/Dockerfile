FROM python:3.11-slim

RUN groupadd -r scheduler && useradd -r -g scheduler scheduler

WORKDIR /app

COPY scheduler/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=scheduler:scheduler scheduler/training_scheduler.py .

RUN mkdir -p /app/logs && chown scheduler:scheduler /app/logs

USER scheduler

CMD ["python", "training_scheduler.py"]
