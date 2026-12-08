FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py seed_demo.py ./
COPY assets ./assets
COPY tracker ./tracker

ENV PORT=8550
EXPOSE 8550

CMD ["sh", "-c", "python seed_demo.py && flet run --web --host 0.0.0.0 --port ${PORT:-8550} main.py"]
