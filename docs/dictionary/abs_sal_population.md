# AbsSalPopulation

Total population and core demographics for Suburbs and Localities (SAL).

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sal_code` | TEXT | no | Composite PK / FK to AbsSuburb. |
| `census_year` | INTEGER | no | Composite PK. (Census-only; 5-yearly cadence). |
| `total_population` | INTEGER | no | Total population count. |
| `population_density` | DECIMAL | yes | People per square kilometer. |
| `median_age` | DECIMAL | yes | Median age overall. |
| `median_age_male` | DECIMAL | yes | Median age for males. |
| `median_age_female` | DECIMAL | yes | Median age for females. |
| `working_age_population` | INTEGER | yes | Population aged 15-64. |
| `working_age_pct` | DECIMAL | yes | Percentage of population aged 15-64. |
| `median_household_income` | DECIMAL | yes | Median weekly household income. |
| `area_sqkm` | DECIMAL | yes | Area in square kilometers. |

## Details

- **Source**: ABS Census Data
- **Primary key**: (`sal_code`, `census_year`)
- **Refresh cadence**: Every 5 years
