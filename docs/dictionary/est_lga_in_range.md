# EstLgaInRange

Junction table mapping transmitters to covered ABS Local Government Areas (LGA).

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Composite PK / FK to DeviceDetails. |
| `lga_code` | BIGINT | no | Composite PK / FK to LGARegion. |
| `area_coverage_pct` | DECIMAL | yes | Percentage of the LGA covered by the device's signal buffer (NULL if this is the primary/host LGA). |

## Details

- **Source**: Derived (spatial join)
- **Primary key**: (`sdd_id`, `lga_code`)
- **Foreign keys**: `sdd_id` -> `DeviceDetails.sdd_id`, `lga_code` -> `LGARegion.lga_code`
- **Refresh cadence**: Rebuilt completely during `etl reset`
