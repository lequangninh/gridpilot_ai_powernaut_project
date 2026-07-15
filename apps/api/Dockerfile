FROM python:3.13-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt apps/api/requirements.txt
RUN pip install --no-cache-dir -r apps/api/requirements.txt

COPY packages/ packages/
COPY services/ services/
COPY apps/api/ apps/api/

RUN pip install --no-cache-dir --no-deps \
    -e packages/shared-schemas \
    -e packages/device-adapters \
    -e services/device-simulator \
    -e services/telemetry \
    -e services/optimization \
    -e services/ai-operations-agent

WORKDIR /app/apps/api
RUN chmod +x entrypoint.sh

EXPOSE 8000

CMD ["./entrypoint.sh"]
