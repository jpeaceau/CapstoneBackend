# SQL

SQL artefacts driving the ETL transformations.

## Structure

- **`ddl/`** — `CREATE TABLE` and `CREATE VIEW` statements for the master DB.
  Numerically-prefixed so they can be executed in order: `01_*`, `02_*`, etc.
- **`transforms/`** — `INSERT INTO ... SELECT ...` and `UPDATE ... FROM ...`
  statements that drive the conform layer. Each file is one logical step.
- **`views/`** — analytical views consumed by Power BI and the validator.
  Stored separately so they can be rebuilt without affecting underlying tables.

## Execution order

For a clean rebuild from an empty database:

1. All files in `ddl/` in lexical order (numeric prefixes guarantee correctness)
2. Staging tables loaded by `cbf-etl stage`
3. All files in `transforms/` in the order driven by `cbf_etl/conform/runner.py`
4. All files in `views/` (order doesn't matter — views are independent)

## Conventions

- File names: lowercase with underscores, `.sql` extension
- Each file starts with a `-- description: ...` comment explaining its purpose
- Use DuckDB-specific syntax where helpful (e.g., `bool_or`, `STRING_AGG`)
- Spatial operations are NOT in SQL files — they're in Python (GeoPandas).
  SQL operates on the post-spatial-join bridge tables only.
