# AbsLgaSubpopulation

Detailed subpopulation strata (e.g., age bands, language groups) for LGAs.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `lga_code` | BIGINT | no | Composite PK / FK to LGARegion. |
| `year` | INTEGER | no | Composite PK (Vintage year). |
| `subpop_dimension` | TEXT | no | Composite PK (e.g., 'Age Group'). |
| `subpop_value` | TEXT | no | Composite PK (e.g., '25-34'). |
| `count` | INTEGER | no | Number of individuals in the subpopulation. |
| `percentage` | DECIMAL | no | Percentage of the total LGA population. |
| `national_percentile` | DECIMAL | yes | Relative rank against all Australian LGAs. |

## Details

- **Source**: ABS Data by Region
- **Primary key**: (`lga_code`, `year`, `subpop_dimension`, `subpop_value`)
- **Refresh cadence**: Annually
