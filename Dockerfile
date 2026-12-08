FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py seed_demo.py ./
COPY assets ./assets
COPY tracker ./tracker

RUN mkdir -p /app/data /app/backups

ENV PORT=8550
ENV TRACKER_DB_PATH=/app/data/activity_tracker.sqlite
EXPOSE 8550

CMD ["sh", "-c", "if [ ! -f \"$TRACKER_DB_PATH\" ]; then python seed_demo.py; fi && flet run -w -n --host 0.0.0.0 --port ${PORT:-8550} main.py"]
