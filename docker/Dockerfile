FROM python:3.11-slim

# System dependencies — GDAL is required by GeoPandas for spatial operations
RUN apt-get update && apt-get install -y --no-install-recommends \
        gdal-bin \
        libgdal-dev \
        cron \
        tzdata \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=Australia/Melbourne
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python dependencies first (better build-cache reuse)
COPY pyproject.toml ./
RUN pip install --no-cache-dir poetry==1.8.* \
    && poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --without dev --no-root

# Install the project
COPY . /app
RUN pip install --no-cache-dir -e .

# Scheduled run via cron
COPY docker/crontab /etc/cron.d/cbf-etl
RUN chmod 0644 /etc/cron.d/cbf-etl \
    && touch /var/log/cbf-etl.log

# Run cron in the foreground so the container stays alive
CMD ["cron", "-f"]
