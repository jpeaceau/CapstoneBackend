# Licence

Regulatory permission for radiocommunications granted to a client.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `licence_no` | TEXT | no | Primary key (e.g. '12345/1'). Includes version suffix if present in ACMA source. |
| `base_licence_no` | TEXT | no | Base identifier before the slash. Used for station-level aggregation. |
| `sublicense_index` | INTEGER | no | Numeric suffix index. Defaults to 1 if no suffix is present in source. |
| `client_no` | BIGINT | no | FK to Client. |
| `licence_category_name` | TEXT | no | Literal categorising the licence. |
| `licence_type_name` | TEXT | no | Literal identifying the licence type. |
| `status` | TEXT | no | Literal indicating the current status (e.g., Issued). |
| `date_issued` | DATE | no | Date the licence was issued. |
| `date_of_effect` | DATE | yes | Date the licence takes effect. |
| `date_of_expiry` | DATE | yes | Date the licence expires. |
| `is_active` | BOOLEAN | no | Binary flag indicating if the licence is currently active. |
| `is_broadcasting` | BOOLEAN | no | Binary flag indicating if it is a broadcasting licence. |
| `call_sign` | TEXT | yes | Station call sign. |
| `on_air_id` | TEXT | yes | On-air identifier. |
| `region_category` | TEXT | yes | Literal defining the region category. |
| `community_interest` | TEXT | yes | Description of the community interest served. |

## Details

- **Source**: ACMA RRL + broadcast `.mdb`
- **Primary key**: `licence_no`
- **Identifier Strategy**: ACMA uses two numbering tracks: "Simple" (no slash) and "Versioned" (with slash). This table preserves the full identifier to maintain 1:1 join integrity with transmitters. Suffixes typically represent concurrent technical assignments (e.g., different frequencies or sites) rather than just historical versions.
- **Foreign keys**: `client_no` -> `Client.client_no`
- **Refresh cadence**: Daily (incremental)
