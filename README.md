# CBF Master Database — Backend

Analytical data platform for the Community Broadcasting Foundation, integrating ACMA, ABS, and ACNC data into a single master database (`master.duckdb`).

## Quick start

The ETL pipeline is fully containerised. No local Python or DuckDB installation is required.

### 1. Setup
```bash
cd infra && make setup
```

### 2. Build and Run
Enter the interactive Docker environment:
- **Linux/Mac**: `./infra/run/run-etl.sh`
- **Windows**: `.\infra\run\run-etl.bat`

### 3. Usage (inside container)
```bash
etl refresh           # Incremental update (new ACMA/ACNC data)
etl refresh --force-geo  # Auto-update if new ABS boundaries are available
etl reset             # Full rebuild (wipes DB and re-downloads everything)
```

## Project structure

- **`data/`**: Master DB and source data (gitignored).
- **`docs/`**: ADRs, Data Dictionary, and [Technical Documentation](docs/README.md).
- **`infra/`**: Docker configuration and execution scripts.
- **`sql/`**: DDL and analytical transformations.
- **`src/`**: ETL orchestrators and spatial processing logic.

## Connecting Power BI
- **Driver**: DuckDB ODBC or MotherDuck Connector.
- **Database Path**: Use the absolute path to `data/master.duckdb`.
- **Mode**: `Import` recommended; set `read_only=true`.
