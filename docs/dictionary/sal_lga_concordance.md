# SalLgaConcordance

Mapping weights linking ABS Suburbs (SAL) to Local Government Areas (LGA).

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sal_code` | TEXT | no | Composite PK / FK to AbsSuburb. |
| `lga_code` | BIGINT | no | Composite PK / FK to LGARegion. |
| `area_weight_pct_raw` | DECIMAL | no | Raw area overlap percentage. |
| `area_weight_pct_applied` | DECIMAL | no | Piecewise threshold-adjusted percentage. |

## Details

- **Source**: ABS Concordance files
- **Primary key**: (`sal_code`, `lga_code`)
- **Refresh cadence**: Annually (with LGA updates)
