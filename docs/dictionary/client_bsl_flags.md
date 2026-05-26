# ClientBSLFlags

Derived flags summarizing the community interest and regional footprint of a client.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `client_no` | BIGINT | no | Primary key / FK to Client. |
| `is_christian` | BOOLEAN | no | Binary flag derived from community interest strings. |
| `is_muslim` | BOOLEAN | no | Binary flag derived from community interest strings. |
| `is_metro` | BOOLEAN | no | Binary flag for metropolitan coverage. |
| `is_suburban` | BOOLEAN | no | Binary flag for suburban coverage. |
| `is_regional` | BOOLEAN | no | Binary flag for regional coverage. |
| `is_remote` | BOOLEAN | no | Binary flag for remote coverage. |

## Details

- **Source**: Derived (ETL conform layer)
- **Primary key**: `client_no`
- **Foreign keys**: `client_no` -> `Client.client_no`
- **Refresh cadence**: Daily (full refresh based on staged data)
