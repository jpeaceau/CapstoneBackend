# CBF Master Database — Backend

Analytical data platform for the Community Broadcasting Foundation, integrating
ACMA radio-licensing data, ABS demographics, and ACNC charity records into a
single master database (`master.duckdb`). This single file acts as the primary 
data source for downstream reporting platforms like Power BI.

## At a glance

- **Master DB**: [DuckDB](https://duckdb.org) (single file, `data/master.duckdb`)
- **Spatial processing**: Python/GeoPandas (`src/cbf_etl/spatial/`)
- **Source data**: ACMA RRL, ACNC Register, ABS ASGS Boundaries (LGA/SAL)
- **Orchestration**: Python 3.11 with DuckDB SQL transforms
- **Environment**: Fully containerised via Docker

## System Architecture & Update Cycle

The pipeline is split into two primary operational modes designed to handle the 
divergent update frequencies of our data sources (Daily ACMA vs. Annual ABS).

1. **`etl refresh`**: An incremental update. It checks for new daily ACMA/ACNC data 
   and performs SQL joins. If it discovers a new annual geographic boundary (LGA) 
   has been published by the ABS, it will prompt the user to perform a reset.
2. **`etl reset`**: A complete system wipe. It deletes all existing database and 
   geographic artifacts, downloads the newest spatial boundaries, and performs 
   a full re-calculation of all spatial intersections and population weights.

## Project structure

```
CapstoneBackend/
├── data/             — Master DB, spatial inputs, source cache (gitignored)
├── data_sources.yml  — Centralised configuration for external download URLs
├── docs/             — ADRs, data dictionaries, design docs, diagrams
├── infra/            — Docker configuration, execution scripts, and Makefile
│   ├── docker/       — Dockerfile and crontab
│   ├── run/          — Executable wrappers to enter the Docker environment
│   └── Makefile      — Setup and dev commands
├── pyproject.toml    — Python dependencies
├── sql/              — DDL, transforms, views
├── src/cbf_etl/      — Python: ETL orchestrators (Refresh vs. Reset)
└── tests/            — pytest suite
```

## Quick start

The entire ETL pipeline operates inside a Docker container. You do not need to install 
Python, DuckDB, or spatial libraries on your host machine.

```bash
# 1. Set up local directories
cd infra && make setup

# 2. Build the Docker image
make docker-build

# 3. Enter the interactive Docker ETL environment
# (Linux/Mac)
./run/run-etl.sh
# (Windows)
.\run\run-etl.bat

# 4. Run the pipeline (from inside the container)
etl refresh  # Incremental update (downloads new ACMA/ACNC, performs joins)
etl reset    # Full rebuild (wipes DB, downloads new Geographies, rebuilds all)
```

## Developer Notes

- **Spatial Logic**: The spatial intersection logic (buffering points into polygons 
  and intersecting with ABS boundaries) resides in `src/cbf_etl/spatial/`.
- **Joins & Weights**: Relational joins and piecewise threshold weight applications 
  are handled via native DuckDB SQL within the orchestrators.
- **Vintages**: The system dynamically scrapes the ABS to determine the 
  `lga_start_date` and `asgs_edition`. These are explicitly saved into the 
  junction tables to ensure longitudinal accuracy in Power BI.
