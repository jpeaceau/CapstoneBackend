# AbsSuburb

ABS Suburbs and Localities (SAL) gazetteer defining geographic bounds.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sal_code` | TEXT | no | Primary key. |
| `sal_name` | TEXT | no | Suburb/locality name. |
| `state` | TEXT | yes | State or territory code. |
| `area_sqkm` | DECIMAL | yes | Area in square kilometers. |
| `is_remainder` | BOOLEAN | no | Flag for non-populated remainder areas. |
| `asgs_edition` | TEXT | no | ASGS Edition (e.g., 2021). |

## Details

- **Source**: ABS SAL gazetteer
- **Primary key**: `sal_code`
- **Refresh cadence**: Every 5 years (ASGS Edition update)
