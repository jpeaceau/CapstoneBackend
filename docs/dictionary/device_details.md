# DeviceDetails

Technical specifications for a single transmitter device associated with a licence.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `sdd_id` | BIGINT | no | Primary key (System Device ID). |
| `site_id` | BIGINT | yes | FK to Site (0..1 relationship). |
| `licence_no` | TEXT | no | FK to Licence (e.g. '12345/1'). Full identifier ensures 1:1 join integrity. |
| `base_licence_no` | TEXT | no | Base identifier before the slash. |
| `sublicense_index` | INTEGER | no | Numeric suffix index. Defaults to 1 if no suffix is present in source. |
| `tech_spec_id` | BIGINT | yes | Technical specification ID from broadcast `.mdb`. |
| `primary_sal_code` | TEXT | yes | Primary Suburb code for the device (nullable if unsited). |
| `primary_lga_code` | BIGINT | yes | Primary LGA code for the device (nullable if unsited). |
| `eirp` | DOUBLE | yes | Effective Isotropic Radiated Power. |
| `eirp_unit` | VARCHAR(8) | yes | Unit of measurement for EIRP. |
| `frequency` | BIGINT | no | Operating frequency. |
| `frequency_type` | TEXT | no | Derived literal (AM, FM, DAB+, DTV-VHF, DTV-UHF). |
| `height` | DOUBLE | yes | Antenna height. |
| `estimated_effect_range_km` | DOUBLE | yes | Derived range in km (nullable due to 0..1 site relationship). |

## Details

- **Source**: ACMA RRL + broadcast `.mdb`
- **Primary key**: `sdd_id`
- **Identifier Strategy**: ACMA uses two numbering tracks: "Simple" (no slash) and "Versioned" (with slash). This table preserves the full identifier to maintain 1:1 join integrity with the Licence table. Suffixes typically represent concurrent technical assignments (e.g., different frequencies or sites) rather than just historical versions.
- **Foreign keys**: `site_id` -> `Site.site_id`, `licence_no` -> `Licence.licence_no`, `primary_sal_code` -> `ABSSuburb.sal_code`, `primary_lga_code` -> `LGARegion.lga_code`
- **Derived fields**:
  - `frequency_type`: Based on source declarations (ADR-0016).
  - `estimated_effect_range_km`: Formula based on EIRP and height.
- **Refresh cadence**: Daily (incremental)
