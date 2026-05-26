# ACNCEntity

Charity registration details from the Australian Charities and Not-for-profits Commission.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `abn` | TEXT | no | Primary key (Australian Business Number). |
| `charity_legal_name` | TEXT | no | Registered name of the charity. |
| `other_organisation_names` | TEXT | yes | Alternative names. |
| `charity_status` | TEXT | no | Literal status (e.g., Registered). |
| `registration_date` | DATE | no | Date of registration. |
| `charity_size` | TEXT | yes | Literal size category. |
| `dgr_endorsement` | BOOLEAN | no | Deductible Gift Recipient status. |
| `is_advancing_religion` | BOOLEAN | no | Charity subtype flag. |
| `is_advancing_education` | BOOLEAN | no | Charity subtype flag. |
| `is_advancing_culture` | BOOLEAN | no | Charity subtype flag. |
| `is_advancing_social_welfare` | BOOLEAN | no | Charity subtype flag. |
| `is_pbi` | BOOLEAN | no | Public Benevolent Institution status. |
| `benefits_aboriginal_tsi` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_females` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_financially_disadvantaged` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_general_community` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_disabled` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_rural_regional_remote` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_religion` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_youth` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_elderly` | BOOLEAN | no | Beneficiary group flag. |
| `benefits_ethnic_groups` | BOOLEAN | no | Beneficiary group flag. |
| `last_synced` | TIMESTAMP | no | ETL sync timestamp. |

## Details

- **Source**: ACNC Charity Register
- **Primary key**: `abn`
- **Refresh cadence**: Weekly/Daily (incremental checks)
