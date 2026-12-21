
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir --retries 10 --timeout 180 -r requirements.txt

COPY backend ./backend

CMD ["python", "-u", "-m", "backend.worker"]
