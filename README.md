# CBF Master Database — Backend

Analytical data platform for the Community Broadcasting Foundation, integrating
ACMA radio-licensing data, ABS demographics, and ACNC charity records into a
single master database that powers Power BI dashboards and an applicant
validation CLI.

## At a glance

- **Master DB**: [DuckDB](https://duckdb.org) (single file, `data/master.duckdb`)
- **Spatial layer**: GeoPackage files in `data/geo/` (loaded once per ASGS edition)
- **Source data**: ACMA RRL (daily), ACNC (weekly), ABS (per-edition), CBF applicants (as supplied)
- **Orchestration**: Python 3.11 with SQL transforms in `sql/`
- **Schedule**: Daily ETL at 04:00 AEST via Docker + cron

## Project structure

```
CapstoneBackend/
├── docs/             — ADRs, data dictionaries, design docs, diagrams
├── sql/              — DDL, transforms, views
├── src/              — Python: ETL orchestrator + validator CLI
├── tests/            — pytest suite + fixtures
├── data/             — Master DB, spatial inputs, source cache (gitignored)
├── docker/           — Dockerfile + crontab for unattended operation
├── pyproject.toml    — Python dependencies
└── Makefile          — convenience commands
```

## Quick start

```bash
# Install dependencies
poetry install

# Initialise the database
make stage
make conform
make mart

# Or run the whole pipeline
make all

# Validate CBF applicant data
cbf-validate path/to/applicants.csv
```

## Documentation

Three priority levels for documentation, in order of importance:

1. **`docs/adr/`** — Architecture Decision Records. The *why* behind every
   non-obvious choice. Read these first to understand the design.
2. **`docs/dictionary/`** — Per-table field definitions. The *what* and the
   *type* of every column in the master DB.
3. **`docs/design/`** — Longer-form design documents, ETL strategies, and
   integration plans.

Plus `docs/diagrams/` for the UML schema diagram (UMLet `.uxf` source and PNG
exports).

## Key design principles

- **Establish first, optimise later**: 3NF-compliant schema, observed access
  patterns guide later denormalisation
- **Daily full reload**: simpler than incremental; atomic swap on success
- **File-based, embedded**: no external database server; one Docker container
  runs the full ETL
- **Source-of-truth lineage**: master DB is authoritative; Power BI is a
  read-only consumer

## Status

In active development. See `docs/adr/` for current architectural decisions.
