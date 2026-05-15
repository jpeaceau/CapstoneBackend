.PHONY: setup stage conform mart all validate audit test lint format docker-build docker-up docker-logs clean

# --- Setup -----------------------------------------------------------------

setup:
	poetry install
	mkdir -p data/source/acma data/source/acnc data/source/cbf_applicants data/geo data/exports
	@echo "Setup complete. Place ABS GeoPackages in data/geo/ before first run."

# --- ETL stages ------------------------------------------------------------

stage:
	cbf-etl stage

conform:
	cbf-etl conform

mart:
	cbf-etl mart

all:
	cbf-etl all

# Recompute derived fields without re-fetching source data
recompute:
	cbf-etl all --skip-fetch

# --- Audit / quality -------------------------------------------------------

audit:
	cbf-etl audit

# --- Validator -------------------------------------------------------------

validate:
	cbf-validate $${INPUT:-data/source/cbf_applicants/latest.csv}

# --- Development -----------------------------------------------------------

test:
	pytest

lint:
	ruff check src/ tests/
	mypy src/

format:
	ruff format src/ tests/
	ruff check --fix src/ tests/

# --- Docker ----------------------------------------------------------------

docker-build:
	docker compose -f docker/docker-compose.yml build

docker-up:
	docker compose -f docker/docker-compose.yml up -d

docker-down:
	docker compose -f docker/docker-compose.yml down

docker-logs:
	docker compose -f docker/docker-compose.yml logs -f

# --- Cleanup ---------------------------------------------------------------

clean:
	find . -type d -name '__pycache__' -exec rm -rf {} +
	find . -type d -name '.pytest_cache' -exec rm -rf {} +
	find . -type d -name '.ruff_cache' -exec rm -rf {} +
	find . -type d -name '.mypy_cache' -exec rm -rf {} +
	rm -rf build/ dist/ *.egg-info/

clean-data:
	@echo "WARNING: This will remove the master.duckdb file."
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ]
	rm -f data/master.duckdb data/master.duckdb.wal
