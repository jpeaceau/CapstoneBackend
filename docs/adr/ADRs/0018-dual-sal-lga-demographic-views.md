# ADR-0018: Provide dual SAL and LGA demographic views

## Status

Accepted

## Date

Decided: 2026-05-12

## Context

ABS publishes demographic data at multiple geographic levels in the ASGS
hierarchy. For this project, two are most relevant:

- **LGA (Local Government Area)** — coarse polygons (~537 in Australia),
  with mixed-cadence data:
  - Annual ERP (Estimated Resident Population)
  - Annual income (ATO taxation statistics)
  - Quarterly building approvals, unemployment
  - 5-yearly Census detail (religion, ancestry, language, etc.)
- **SAL (Suburb and Locality)** — fine polygons (~15,000), with
  Census-only data on a 5-yearly cadence. No annual ERP at SAL level.

The existing schema (v1.0.3) carries demographics only at LGA level
(`AbsLgaPopulation`, `AbsLgaSubpopulation`), with SAL demographics
inherited via the `SalLgaConcordance` junction. This forces every
suburb in an LGA to inherit the LGA's average demographics, which is
inappropriate for the project's primary analytical questions:

- *Which transmitter covers which specific community demographic?*
- *Where are there demographic gaps in community broadcasting coverage
  (e.g., high-diversity regions with low community radio reach)?*

A 4 kW community FM transmitter in inner Sydney reaches ~3–5 SALs
(perhaps 30k–50k people in specific neighbourhoods). Reporting that as
"covers Sydney LGA (pop. 250k)" or "covers Brisbane LGA (pop. 1.27M)"
erases the very suburb-level community character that CBF grant
decisions hinge on.

The opposite trade-off — dropping LGA and using SAL only — loses the
annual ERP and the LGA-policy framing that CBF's grant administration
uses to compare regions.

## Decision

Provide both geographic views in the schema as parallel dimensional
tables:

- `AbsLgaPopulation` + `AbsLgaSubpopulation` — already exists; carries
  mixed-cadence LGA data including annual ERP
- `AbsSalPopulation` + `AbsSalSubpopulation` — new in v1.0.4; carries
  Census-only SAL data

Both pairs follow the same structure (population dimension + long-form
subpopulation table) so that downstream consumers can query either
level with the same patterns. Each pair is FK-linked to its respective
geographic dimension (`ABSSuburb` for SAL, `LGARegion` for LGA), with
the `SalLgaConcordance` junction available for cross-level analysis.

The SAL pair differs from the LGA pair in three documented ways:

1. **`censusYear` instead of `year`** — emphasises 5-yearly cadence
   and prevents readers from assuming annual fill-in. SAL rows exist
   only for 2011, 2016, 2021 (and 2026 once released).
2. **`unemploymentRate` is omitted** — SALM (Small Area Labour Markets)
   is not published at SAL.
3. **`count` and `percentage` are nullable** at SAL level — ABS Census
   cell suppression for privacy is more aggressive at SAL granularity,
   particularly for small subpopulations in small suburbs. At LGA
   level these fields remain `{NOT NULL}` because suppression is rare
   at LGA cell sizes.

Alternatives considered:

- **LGA-only (current schema)**: rejected. Erases suburb-level
  community character which is central to the project's analytical
  questions.
- **SAL-only**: rejected. Loses annual ERP and the LGA framing CBF
  uses for grant administration; forces consumers to aggregate every
  cross-LGA comparison from ~15,000 polygons.
- **Compute SAL aggregates from Mesh Block ERP**: provides annual
  freshness for raw population at SAL granularity but doesn't
  reproduce the rich Census attributes (religion, ancestry, language)
  that drive demographic gap analysis. Could be revisited as a
  derived view if annual SAL population becomes necessary.
- **Store diversity / gap-score metrics as columns**: rejected.
  Diversity metric definitions (entropy, top-N concentration,
  weighted dispersion) are downstream analytical choices that will
  iterate independently of the raw data. Keep the tables as raw
  Census facts; build metric views on top.

## Consequences

- **Positive**:
  - Suburb-level demographic detail is queryable directly without
    inheriting LGA averages.
  - Cross-LGA comparison and grant-administration framing remain
    available through the LGA pair.
  - Symmetric structure (population + long-form subpopulation at
    both levels) means downstream queries follow the same patterns
    at either granularity.
  - Enables direct construction of "demographic coverage gap"
    analyses that compare community broadcasting reach
    (`EstAbsSuburbsInRange`) against suburb-level demographic
    composition.
  - Suppression-aware nullability at SAL level lets ABS data flow
    through ETL without forcing fabricated zeros for suppressed cells.
- **Negative**:
  - Data volume increases. `AbsSalSubpopulation` is ~30× larger than
    `AbsLgaSubpopulation` (~15,000 SALs × ~4 Census years × ~30
    subpopulation dimensions × ~10 values per dimension ≈ 18M rows).
    Still well within DuckDB/Parquet capacity but worth being aware
    of for query planning.
  - Cross-level consistency risk: aggregating SAL counts within an LGA
    will not exactly equal the LGA-level Census count, due to Census
    suppression and ABS rounding/randomisation. Documented in the data
    dictionary; downstream consumers must pick a level per question
    rather than mix.
  - Reading the diagram now requires distinguishing `year` (annual at
    LGA) from `censusYear` (5-yearly at SAL). Mitigated by explicit
    column naming in the schema.
- **Trigger to revisit**:
  - If ABS begins publishing annual SAL-level population estimates
    routinely, reconsider whether `censusYear` should become `year`.
  - If data volume in `AbsSalSubpopulation` causes query-performance
    issues, consider materialising frequently-queried subpopulation
    dimensions as wide tables or partitioning by `censusYear`.
  - If CBF analysis converges on a fixed set of SAL-level
    diversity/accessibility metrics, consider promoting them from
    derived views to materialised columns.
  - If a 2026 Census release reveals SAL boundary changes that break
    the time-series joins, revisit the `censusYear` PK to include
    an `asgsEdition` component for boundary-version disambiguation.
