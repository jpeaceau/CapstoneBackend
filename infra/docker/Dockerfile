FROM python:3.12-slim

# System dependencies — GDAL is required by GeoPandas, build-essential/cmake for CoopBoost
RUN apt-get update && apt-get install -y --no-install-recommends \
        gdal-bin \
        libgdal-dev \
        mdbtools \
        curl \
        unzip \
        build-essential \
        cmake \
        libpython3-dev \
        tzdata \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=Australia/Melbourne

WORKDIR /app

# Install poetry
COPY pyproject.toml ./
RUN pip install --no-cache-dir poetry==1.8.* \
    && poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --without dev

# Copy project files
COPY . /app

# Install the project itself in editable mode
RUN pip install --no-cache-dir -e .

# Add /usr/local/bin to PATH for etl command
ENV PATH="/root/.local/bin:$PATH"

# Set up the cron job
COPY infra/docker/crontab /etc/cron.d/cbf-etl
RUN chmod 0644 /etc/cron.d/cbf-etl \
    && touch /var/log/cbf-etl.log

# Add help command to bashrc
RUN echo 'echo "CBF Master DB - Interactive CLI"' >> /root/.bashrc \
    && echo 'echo "-------------------------------"' >> /root/.bashrc \
    && echo 'echo "Available commands:"' >> /root/.bashrc \
    && echo 'echo "  etl refresh   - Incremental update (Sync new files)"' >> /root/.bashrc \
    && echo 'echo "  etl reset     - Full refresh (Wipe and re-download everything)"' >> /root/.bashrc \
    && echo 'echo "  etl --help    - Show details"' >> /root/.bashrc \
    && echo 'echo ""' >> /root/.bashrc

CMD ["cron", "-f"]
