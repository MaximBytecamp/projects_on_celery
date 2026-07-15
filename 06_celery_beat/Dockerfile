FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN addgroup --system celery \
    && adduser --system --ingroup celery celery \
    && mkdir -p /app/data /var/lib/celery/beat \
    && chown -R celery:celery /app /var/lib/celery

COPY --chown=celery:celery . .

USER celery
