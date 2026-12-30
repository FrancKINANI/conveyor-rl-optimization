FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    LAB_DATA_DIR=/app/lab/data

WORKDIR /app

COPY lab/backend/requirements.txt lab/backend/requirements.txt
RUN pip install --no-cache-dir -r lab/backend/requirements.txt

COPY config config
COPY src src
COPY lab/backend lab/backend
RUN chmod -R a+rX /app/config /app/src /app/lab/backend

RUN useradd --create-home --uid 10001 lab \
    && mkdir -p /app/lab/data \
    && chown -R lab:lab /app/lab/data

USER lab
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--app-dir", "lab/backend", "--host", "0.0.0.0", "--port", "8000"]
