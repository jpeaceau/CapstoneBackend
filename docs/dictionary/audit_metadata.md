# AuditMetadata

ETL execution metadata and system audit logs.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `key` | TEXT | no | Unique identifier for the audit entry (e.g. 'last_etl_run'). |
| `value` | TIMESTAMP | no | The timestamp associated with the entry. |
| `description` | TEXT | yes | Human-readable explanation of what this audit point represents. |

## Details

- **Source**: System-generated during ETL orchestration.
- **Primary key**: `key`
- **Refresh cadence**: Updated at the end of every successful `refresh` or `reset` run.
