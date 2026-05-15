# ADR-0001: Use DuckDB as the master database

## Status

Accepted

## Date

Decided: 2026-04-20

## Context

The CBF master database integrates data from ACMA (daily), ABS (multi-year),
ACNC (weekly), and internal CBF applicant data into a single analytical
schema. Spatial matching against ABS SAL / Mesh Block boundaries is required
to derive per-site coverage and demographic context.

The system must run unattended for daily updates without DBA support, serve
Power BI dashboards via a standard connector, and handle moderate data volumes
(~hundreds of MB after ETL). Spatial work occurs only during the daily ETL
window — not at query runtime — so spatial-engine maturity matters less than
ease of operational maintenance.


## Decision

DuckDB was chosen for its lightweight footprint, support for multiple geographical
formats, and ability to run without a hosted server (while remaining migratable to one

We considered:
- PostgreSQL + PostGIS: A strong spatial engine, but requires server administration.
- SQLite + SpatiaLite: Lightweight, but slower compared to DuckDB.
- BigQuery / data warehousing: Overkill, requires a vendor dependency and additional costs.

## Consequences

- **Positive**:
  - The system works regardless if there is a server or not, with the schema already being well-formed to move into a hosted server.
  - Fast columnar analytical-related queries, suitable for our use-case.
  - Native connection to PowerBI.
  - Single-file backup, very portable.
- **Negative**:
  - DuckDB is newer technology, the community is smaller.
  - Concurrent ETL processes won't work, not required under the current data and operations, but might be a limiting factor if more data is considered.
- **Neutral**:
  - The schema is portable, future migration to PostgreSQL is manageable when required.
- **Trigger to revisit**:
  - If the file size becomes greater (> 10GB).
  - If spatial work is required in real-time (at the time of writing this, PostgreSQL would then be appropriate).
  - If multi-user writing is required. Writing is to occur only once daily, or during a manual refresh.
