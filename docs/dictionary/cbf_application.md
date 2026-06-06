# CBFApplication

Represents an application made to the Community Broadcasting Foundation (CBF) for a grant or service.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `application_id` | BIGINT | no | Primary key. |
| `abn` | TEXT | no | FK to ACNCEntity. Used to link the applicant to their charity/business registration details. |
| `application_approved` | BOOLEAN | no | Binary flag indicating if the application was approved for funding. |
| `funding_amount` | DECIMAL | yes | The amount of funding granted (nullable if not approved or amount not specified). |
| ... | ... | ... | Additional columns can be dynamically mapped via `field_mapping.yml`. |

## Details

- **Source**: CBF Applicant Data (provided as CSV mapped via `field_mapping.yml`)
- **Primary key**: `application_id`
- **Foreign keys**: `abn` -> `ACNCEntity.abn`
- **Refresh cadence**: Manual / User-provided
