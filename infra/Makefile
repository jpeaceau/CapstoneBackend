.PHONY: setup audit test lint format docker-build docker-up docker-logs clean clean-data

# --- Setup -----------------------------------------------------------------

setup:
	cd .. && poetry install
	mkdir -p ../data/source/acma ../data/source/acnc ../data/source/abs_geo_raw ../data/geo ../data/source/cbf_application
	@if [ ! -f ../data/source/cbf_application/field_mapping.yml ]; then \
		echo "abn: 'abn'" > ../data/source/cbf_application/field_mapping.yml; \
		echo "fundingApproved: 'fundingApproved'" >> ../data/source/cbf_application/field_mapping.yml; \
		echo "fundingAmount: 'fundingAmount'" >> ../data/source/cbf_application/field_mapping.yml; \
	fi
	@echo "Setup complete."
	@echo "-----------------------------------------------------------------------"
	@echo "MANUAL DATA MAINTENANCE REQUIRED:"
	@echo "1. ABS GeoParquet (data/geo/):"
	@echo "   - SAL Boundaries: Update every 5 years (Next: ~2026/27)"
	@echo "   - LGA Boundaries: Update annually every July (Next: July 2025)"
	@echo "2. ABS Geography Source (data/source/abs_geo_raw/):"
	@echo "   - Place Mesh Block Concordance and Population (ERP) files here."
	@echo "3. CBF Applications (data/source/cbf_application/):"
	@echo "   - Place applicant CSVs here. Adjust field_mapping.yml if your headers differ."
	@echo "-----------------------------------------------------------------------"

# --- Audit / quality -------------------------------------------------------

audit:
	cd .. && poetry run etl audit

# --- Development -----------------------------------------------------------

test:
	cd .. && poetry run pytest

lint:
	cd .. && poetry run ruff check src/ tests/
	cd .. && poetry run mypy src/

format:
	cd .. && poetry run ruff format src/ tests/
	cd .. && poetry run ruff check --fix src/ tests/

# --- Docker ----------------------------------------------------------------

docker-build:
	cd .. && docker compose -f infra/docker/docker-compose.yml build

docker-up:
	cd .. && docker compose -f infra/docker/docker-compose.yml up -d

docker-down:
	cd .. && docker compose -f infra/docker/docker-compose.yml down

docker-logs:
	cd .. && docker compose -f infra/docker/docker-compose.yml logs -f

# --- Cleanup ---------------------------------------------------------------

clean:
	cd .. && find . -type d -name '__pycache__' -exec rm -rf {} +
	cd .. && find . -type d -name '.pytest_cache' -exec rm -rf {} +
	cd .. && find . -type d -name '.ruff_cache' -exec rm -rf {} +
	cd .. && find . -type d -name '.mypy_cache' -exec rm -rf {} +
	cd .. && rm -rf build/ dist/ *.egg-info/

clean-data:
	@echo "WARNING: This will remove the master.duckdb file."
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ]
	rm -f ../data/master.duckdb ../data/master.duckdb.wal
