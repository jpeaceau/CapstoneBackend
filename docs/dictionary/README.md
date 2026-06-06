# Data Dictionary

Per-class field definitions for the CBF Master Database. Each markdown file
documents one analytical class with its columns, types, constraints, and
semantics.

## How to read these

Each table follows the same shape:

| Column | Type | Nullable | Description |
|---|---|:-:|---|
| field_name | TYPE | yes / no | What it means and where it comes from |

Plus sections for:

- **Source** — where the data originates (ACMA RRL / broadcast `.mdb` / ABS /
  ACNC / derived)
- **Primary key** — composite or single
- **Foreign keys** — outgoing references
- **Derived fields** — fields computed at ETL and the rules that produce them
- **Refresh cadence** — how often this table is rebuilt

## Index

| Class | File | Source |
|---|---|---|
| `Client` | [client.md](client.md) | ACMA RRL |
| `Licence` | [licence.md](licence.md) | ACMA RRL + broadcast `.mdb` |
| `DeviceDetails` | [device_details.md](device_details.md) | ACMA RRL + broadcast `.mdb` |
| `Site` | [site.md](site.md) | ACMA RRL |
| `ClientBSLFlags` | [client_bsl_flags.md](client_bsl_flags.md) | Derived |
| `ACNCEntity` | [acnc_entity.md](acnc_entity.md) | ACNC charity register |
| `AbsSuburb` | [abs_suburb.md](abs_suburb.md) | ABS SAL gazetteer |
| `EstAbsSuburbsInRange` | [est_abs_suburbs_in_range.md](est_abs_suburbs_in_range.md) | Derived (spatial join) |
| `SalLgaConcordance` | [sal_lga_concordance.md](sal_lga_concordance.md) | ABS concordance file |
| `LGARegion` | [lga_region.md](lga_region.md) | ABS |
| `AbsLgaPopulation` | [abs_lga_population.md](abs_lga_population.md) | ABS Data by Region |
| `AbsLgaSubpopulation` | [abs_lga_subpopulation.md](abs_lga_subpopulation.md) | ABS Data by Region |
| `AuditMetadata` | [audit_metadata.md](audit_metadata.md) | Derived (ETL Audit) |

## Conventions

- Field names use `snake_case`
- Types follow DuckDB conventions: `BIGINT`, `TEXT`, `DOUBLE`, `DECIMAL(p,s)`,
  `DATE`, `TIMESTAMP`, `BOOLEAN`
- "Literal" fields are `TEXT` with a CHECK constraint listing accepted values
- Derived fields show the computation rule under "Derived fields"
