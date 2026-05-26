# LGARegion

Local Government Area administrative boundaries.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `lga_code` | BIGINT | no | Primary key. |
| `lga_name` | TEXT | no | Local Government Area name. |
| `state` | TEXT | yes | State or territory code. |
| `area_sqkm` | DECIMAL | yes | Area in square kilometers. |
| `lga_start_date` | DATE | no | Date the LGA boundary vintage began. |

## Details

- **Source**: ABS
- **Primary key**: `lga_code`
- **Refresh cadence**: Annually
