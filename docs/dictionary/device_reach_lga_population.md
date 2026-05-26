# DeviceReachLgaPopulation

Derived analytical table providing coverage-weighted population estimates for a specific device based on the Local Government Areas (LGA) it reaches.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Composite PK / FK to DeviceDetails (inherited from ReachPopulationClass). |
| `year` | INTEGER | no | Composite PK. |
| `est_total_population` | INTEGER | no | Coverage-weighted estimate of total population. |
| `est_working_age_population` | INTEGER | yes | Coverage-weighted estimate of working age population. |
| `est_pop_weighted_median_age` | DECIMAL | yes | Estimated median age. |
| `est_pop_weighted_median_hh_income` | DECIMAL | yes | Estimated median household income. |
| `est_unemployment_rate` | DECIMAL | yes | Estimated unemployment rate. |
| `lga_count` | INTEGER | no | Number of unique LGAs reached by this device. |
| `is_reach_fragmented` | BOOLEAN | no | Binary flag indicating if the reach is highly fragmented across LGAs. |
| `fragmentation_index` | DECIMAL | no | Numeric index representing the degree of fragmentation. |

## Details

- **Source**: Derived (ETL refresh)
- **Primary key**: (`sdd_id`, `year`)
- **Refresh cadence**: Rebuilt completely during `etl reset` or updated during `etl refresh`.
