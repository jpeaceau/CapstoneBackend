# DeviceReachSalPopulation

Derived analytical table providing coverage-weighted population estimates for a specific device based on the Suburbs and Localities (SAL) it reaches.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Composite PK / FK to DeviceDetails (inherited from ReachPopulationClass). |
| `census_year` | INTEGER | no | Composite PK. |
| `est_total_population` | INTEGER | no | Coverage-weighted estimate of total population. |
| `est_working_age_population` | INTEGER | yes | Coverage-weighted estimate of working age population. |
| `est_pop_weighted_median_age` | DECIMAL | yes | Estimated median age. |
| `est_pop_weighted_median_hh_income` | DECIMAL | yes | Estimated median household income. |
| `sal_count` | INTEGER | no | Number of unique SALs reached by this device. |

## Details

- **Source**: Derived (ETL refresh)
- **Primary key**: (`sdd_id`, `census_year`)
- **Refresh cadence**: Rebuilt completely during `etl reset` or updated during `etl refresh`.
