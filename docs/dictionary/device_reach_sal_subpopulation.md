# DeviceReachSalSubpopulation

Derived analytical table providing coverage-weighted subpopulation estimates for a specific device based on the Suburbs and Localities (SAL) it reaches.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Composite PK / FK to DeviceDetails (inherited from ReachPopulationClass). |
| `census_year` | INTEGER | no | Composite PK. |
| `subpop_dimension` | TEXT | no | Composite PK. |
| `subpop_value` | TEXT | no | Composite PK. |
| `est_count` | INTEGER | yes | Coverage-weighted estimate of the subpopulation count. |
| `est_percentage` | DECIMAL | yes | Coverage-weighted estimate of the subpopulation percentage. |

## Details

- **Source**: Derived (ETL refresh)
- **Primary key**: (`sdd_id`, `census_year`, `subpop_dimension`, `subpop_value`)
- **Refresh cadence**: Rebuilt completely during `etl reset` or updated during `etl refresh`.
