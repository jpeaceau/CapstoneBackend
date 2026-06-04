# Documentation

This directory contains the architectural and technical documentation for the CBF Master Database project.

## Architecture at a Glance

- **Master DB**: [DuckDB](https://duckdb.org) (single file, `data/master.duckdb`)
- **Spatial processing**: Python/GeoPandas (`src/cbf_etl/spatial/`)
- **Source data**: ACMA RRL, ACNC Register, ABS ASGS Boundaries (LGA/SAL)
- **Orchestration**: Python 3.11 with DuckDB SQL transforms
- **Environment**: Fully containerised via Docker

## Update Cycle

The pipeline is split into two primary operational modes designed to handle the divergent update frequencies of our data sources:

1. **`etl refresh`**: An incremental update. It checks for new daily ACMA/ACNC data and performs SQL joins. If it discovers a new annual geographic boundary (LGA) has been published by the ABS, it will prompt the user to perform a refresh with updated boundaries.
2. **`etl reset`**: A complete system wipe. It deletes all existing database and geographic artifacts, downloads the newest spatial boundaries, and performs a full re-calculation of all spatial intersections and population weights.

## Key technical components

- **Spatial Logic**: Radial buffering and point-in-polygon intersections reside in `src/cbf_etl/spatial/`.
- **Joins & Weights**: Relational joins and population weight applications are handled via native DuckDB SQL.
- **Data Dictionary**: See [docs/dictionary/](dictionary/README.md) for table and column definitions.
- **Decision Log**: See [docs/adr/](adr/README.md) for the Architecture Decision Records (ADRs).

## Developer Notes

- **Vintages**: The system dynamically scrapes the ABS to determine the `lga_start_date` and `asgs_edition`. These are saved into junction tables to ensure longitudinal accuracy in Power BI.
- **Path Portability**: When connecting Power BI, use absolute paths or Power BI Parameters as recommended in the usage guide.
