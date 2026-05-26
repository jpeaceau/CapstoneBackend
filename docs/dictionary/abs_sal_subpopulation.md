# AbsSalSubpopulation

Detailed subpopulation strata for Suburbs and Localities (SAL).

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sal_code` | TEXT | no | Composite PK / FK to AbsSuburb. |
| `census_year` | INTEGER | no | Composite PK. |
| `subpop_dimension` | TEXT | no | Composite PK (e.g., 'Age Group'). |
| `subpop_value` | TEXT | no | Composite PK (e.g., '25-34'). |
| `count` | INTEGER | yes | Number of individuals (nullable due to cell suppression). |
| `percentage` | DECIMAL | yes | Percentage of the total SAL population (nullable). |
| `national_percentile` | DECIMAL | yes | Relative rank against all Australian SALs (nullable). |

## Details

- **Source**: ABS Census Data
- **Primary key**: (`sal_code`, `census_year`, `subpop_dimension`, `subpop_value`)
- **Refresh cadence**: Every 5 years
