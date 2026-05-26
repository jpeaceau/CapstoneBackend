# Site

Physical location of a transmitter tower.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `site_id` | BIGINT | no | Primary key. |
| `latitude` | DOUBLE | no | Geographic latitude (GDA2020/EPSG:7844). |
| `longitude` | DOUBLE | no | Geographic longitude (GDA2020/EPSG:7844). |
| `elevation` | DOUBLE | yes | Elevation above sea level. |
| `hcis_l2` | VARCHAR(8) | yes | Hierarchical Cell Identification Scheme level 2. |

## Details

- **Source**: ACMA RRL
- **Primary key**: `site_id`
- **Refresh cadence**: Daily (incremental)
