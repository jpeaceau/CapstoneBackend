# AbsLgaPopulation

Total population and core demographics for Local Government Areas.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `lga_code` | BIGINT | no | Composite PK / FK to LGARegion. |
| `year` | INTEGER | no | Composite PK (Vintage year). |
| `total_population` | INTEGER | no | Estimated Resident Population. |
| `population_density` | DECIMAL | yes | People per square kilometer. |
| `median_age` | DECIMAL | yes | Median age overall. |
| `median_age_male` | DECIMAL | yes | Median age for males. |
| `median_age_female` | DECIMAL | yes | Median age for females. |
| `working_age_population` | INTEGER | yes | Population aged 15-64. |
| `working_age_pct` | DECIMAL | yes | Percentage of population aged 15-64. |
| `median_household_income` | DECIMAL | yes | Median weekly household income. |
| `unemployment_rate` | DECIMAL | yes | Unemployment percentage. |
| `area_sqkm` | DECIMAL | yes | Area in square kilometers. |

## Details

- **Source**: ABS Data by Region
- **Primary key**: (`lga_code`, `year`)
- **Refresh cadence**: Annually
