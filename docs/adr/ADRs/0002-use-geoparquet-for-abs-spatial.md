# ADR-0002: Use GeoParquet for ABS spatial data

## Status

Accepted

## Date

Decided: 2026-05-11

## Context

A method of joining ABS suburbs and regions onto the longitude and latitude
values of each ACMA site and surrounding regions with respect to an estimated
effect range is sought to enable various views of geographical analysis.

Considering DuckDB, the two file-format candidates were GeoParquet and
GeoPackage. (GeoPandas is the Python library used to read either format;
it is not itself a file format.)

## Decision

GeoParquet was chosen. Considerations:

- Both GeoParquet and GeoPackage migrate cleanly to PostgreSQL+PostGIS if
  the project ever requires it.
- GeoParquet has stronger compression (two to five times less space required).
- GeoParquet's columnar storage gives faster file loads and lower I/O, which
  is the dominant cost in our daily ETL spatial work.
- A key factor is that while daily data refreshes are scheduled, a manual
  refresh option is also available. Given it is unknown how often refreshes
  will occur across the lifespan of the project, GeoParquet's per-refresh
  benefits compound over time.

## Consequences

- **Positive**:
  - Both GeoParquet and GeoPackage cleanly migrate to PostgreSQL+PostGIS
    if needed.
  - Smaller storage footprint and faster repeated loads, benefiting any
    workflow that re-reads the spatial layer.
- **Negative**:
  - A one-time cost to convert the ABS-published GeoPackage source to
    GeoParquet is required per ASGS edition (~5-yearly).
- **Neutral**:
  - GeoParquet is slower than GeoPackage on row-level operations, but those
    are rare in our workflow; the trade-off is net positive.
- **Trigger to revisit**:
  - If row-wise operations heavily increase, consider GeoPackage instead.
  - If additional spatial data sources are added and are not already
    available in GeoParquet, a cost-benefit analysis is to be performed.
  - If ABS begins publishing GeoParquet natively, the one-time conversion
    cost disappears and this decision becomes unambiguously better.
