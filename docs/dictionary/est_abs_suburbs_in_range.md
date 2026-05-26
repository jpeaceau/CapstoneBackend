# EstAbsSuburbsInRange

Junction table mapping transmitters to covered ABS suburbs.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Composite PK / FK to DeviceDetails. |
| `sal_code` | TEXT | no | Composite PK / FK to AbsSuburb. |
| `area_coverage_pct` | DECIMAL | yes | Percentage of the suburb covered by the device's signal buffer (NULL if this is the primary/host suburb). |

## Details

- **Source**: Derived (spatial join)
- **Primary key**: (`sdd_id`, `sal_code`)
- **Foreign keys**: `sdd_id` -> `DeviceDetails.sdd_id`, `sal_code` -> `AbsSuburb.sal_code`
- **Refresh cadence**: Rebuilt completely during `etl reset`
