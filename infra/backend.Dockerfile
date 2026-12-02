FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/backend/requirements.txt
RUN python -m playwright install --with-deps chromium

COPY backend /app/backend
COPY engine /app/engine
COPY infra/render-backend-start.sh /app/infra/render-backend-start.sh
WORKDIR /app/backend

RUN mkdir -p /app/backend/media /app/backend/staticfiles \
    && useradd --create-home --uid 10001 browserpilot \
    && chown -R browserpilot:browserpilot /app /ms-playwright
USER browserpilot

EXPOSE 10000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "120"]
