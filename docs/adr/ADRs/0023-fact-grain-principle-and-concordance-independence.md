# ADR-0023: Fact-grain principle and Concordance independence from facts

## Status

Accepted

## Date

Decided: 2026-05-13

## Context

As the schema evolved through v1.0.0 → v1.0.7, a recurring design
question emerged: when adding a new query pattern (e.g.,
"per-device LGA demographics," "per-device SAL coverage list"), should
we add columns to an existing fact table, or introduce a new layer?

The temptation in each case was to **denormalise across grains** —
e.g., adding `sddId` to `AbsLgaSubpopulation` to make "demographics
reached by this device" a single-table read. Doing so each time would
produce a fact-table family with explosive row counts, unclear
provenance, and inconsistent grains that confuse Power BI's join
inference.

The Concordance presented a related question: should it bridge the
fact tables (e.g., `SalLgaConcordance` connecting to
`AbsLgaPopulation`)? Doing so would let LGA-anchored queries reach
SAL data via the junction, but at the cost of making the cross-level
M:N conflict visible on the fact-table hot path.

Without an explicit principle, each new request risks producing a
defensible-in-isolation but globally inconsistent schema choice.

## Decision

Adopt two related principles as the schema's structural rule:

### 1. Fact-grain principle

**Every fact table stays at its natural single-dimension grain.**
Cross-grain analytics live in derived layers (e.g., the `«derived»`
materialised reach tables — ADR-0019 / ADR-0022) or in query-time
joins through the existing junction tables.

Concretely:

- `AbsSalPopulation` is at `(salCode, censusYear)` grain — no `sddId`
  or `lgaCode` columns
- `AbsLgaPopulation` is at `(lgaCode, year)` grain — no `salCode` or
  `sddId` columns
- `EstAbsSuburbsInRange` is at `(sddId, salCode)` grain — a junction,
  not a fact
- `DeviceReachLgaPopulation` is at `(sddId, year)` grain — a derived
  per-device aggregate

If a query needs facts at a different grain, the answer is **a view or
a derived table**, not a column added to an existing fact.

### 2. Concordance independence from facts

**`SalLgaConcordance` connects only to its two parent dimensions
(`ABSSuburb` and `LGARegion`).** It does **not** connect to any fact
table.

Consequences for the diagram:

- `AbsLgaPopulation` and `AbsLgaSubpopulation` have FKs only to
  `LGARegion`
- `AbsSalPopulation` and `AbsSalSubpopulation` have FKs only to
  `ABSSuburb`
- The Concordance has no participating FK in any fact-to-fact path
- Cross-level imputation (e.g., estimating SAL values from LGA
  values when only LGA is published) is an **explicit query-time
  traversal**: `Fact_A → Dim_A → Concordance → Dim_B → Fact_B`

This makes the cross-level M:N conflict visible only when an analyst
is consciously bridging levels. It cannot leak silently into a
naive star-schema query.

Alternatives considered:

- **Allow facts at multiple grains** (e.g., `AbsLgaSubpopulation`
  with optional `salCode`): rejected. Mixed-grain facts inflate row
  counts, blur provenance (is this row an aggregate or a measurement?),
  and confuse Power BI's join graph.
- **Connect the Concordance to facts** (e.g., a relation
  `SalLgaConcordance → AbsLgaPopulation`): rejected. Forces every
  LGA-anchored query to either deduplicate via the concordance or
  accept inflated row counts (the M:N produces multiple rows per
  LGA-year). Pulls the cross-level conflict onto the hot path.
- **One mega fact table with all dimensions**: rejected (also at
  ADR-0022). Mixes incompatible grains, produces many NULLs, and
  defeats the Power BI star-schema rendering.

## Consequences

- **Positive**:
  - Each fact table has exactly one natural grain → clear DDL,
    predictable row counts, unambiguous PKs.
  - Power BI's model view sees clean star schemas (LGA-anchored and
    SAL-anchored) with the Concordance as a clearly-distinct bridge
    element.
  - Cross-level conflict (M:N at boundary SALs) is contained to the
    Concordance, where its area weights make the resolution
    explicit.
  - Adding new query patterns has a clear rule: either a view or a
    new `«derived»` table at a single natural grain; never an extra
    column on an existing fact.
  - The materialised reach pattern (ADR-0019, ADR-0022) is the
    canonical mechanism for cross-grain access without
    cross-grain facts.
- **Negative**:
  - Cross-level queries require multi-hop joins. Mitigated by
    DuckDB's join performance (these aren't hot-path queries) and
    by the materialised reach tables which pre-compute the common
    cross-grain aggregates.
  - Adding a new `«derived»` table for each genuine cross-grain
    use case grows the table count. Acceptable cost — the
    proliferation is bounded by the analytical surface area and
    each table is independently auditable.
  - Cross-level imputation (e.g., per-SAL estimates of LGA-only ABS
    measures) is more visible in SQL than it would be in a
    "everything joins to everything" schema. Treated as a
    *positive* — provenance of estimates should be conspicuous.
- **Trigger to revisit**:
  - If Mesh Block ERP is adopted as the atomic spatial unit, the
    SAL-LGA conflict largely dissolves (each Mesh Block has
    exactly one parent SAL and one parent LGA). At that point,
    the Concordance becomes derivable from Mesh Block aggregation
    and its standalone role may shrink further.
  - If a future fact table genuinely belongs at two grains
    simultaneously (e.g., per-device, per-licence), revisit
    whether the abstract-class pattern can capture that or
    whether two fact tables are needed.
  - If query patterns accumulate that consistently need a specific
    cross-grain shape, promote the pattern to a stored derived
    table rather than continuing to compute in queries.
