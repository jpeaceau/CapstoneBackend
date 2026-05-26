# Client

Represents an individual or organization holding a radiocommunications licence.

## Schema

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| `client_no` | BIGINT | no | Primary key. |
| `client_type` | TEXT | no | Literal classification (e.g., Company, Individual). |
| `client_fee_status` | TEXT | yes | Literal indicating fee status. |
| `industry_category` | TEXT | yes | Literal categorizing industry. |
| `licencee` | TEXT | no | Name of the licence holder. |
| `trading_name` | TEXT | yes | Trading name of the organisation. |
| `acn` | TEXT | yes | Australian Company Number. |
| `abn` | TEXT | yes | Australian Business Number. |
| `postal_suburb` | TEXT | yes | Postal suburb name. |
| `postal_postcode` | TEXT | yes | Postal postcode. |

## Details

- **Source**: ACMA RRL
- **Primary key**: `client_no`
- **Refresh cadence**: Daily (incremental)
