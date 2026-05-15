# ADR-0019: Materialised reach pattern for per-device demographic aggregates

## Status

Accepted

## Date

Decided: 2026-05-13

## Context

The primary consumer of the analytical mart is Power BI, with a CLI
validator as a secondary consumer. Both consume per-device demographic
reach figures — e.g. *"this transmitter reaches an estimated 23,500
people, of whom 6,200 identify as Muslim and 2,100 as Indigenous"* —
that derive from joining:

- Per-device coverage (`EstAbsSuburbsInRange` or `EstLgaInRange`)
- Per-region demographics (`AbsSal*` or `AbsLga*`)
- For LGA-via-SAL paths: the `SalLgaConcordance` with `areaWeightPct`

Computing these aggregates at query time means every Power BI dashboard
refresh re-runs a multi-join aggregation across ~100k devices and
millions of demographic rows. The stakeholder flagged latency as a
concern. Power BI cannot reasonably perform weighted SUM aggregations
fast enough for interactive dashboards if the work is left to query
time.

The full daily reload (ADR-0003) gives us a natural cache invalidation
boundary: every refresh regenerates everything, so materialised
aggregates never drift from their inputs.

## Decision

Introduce a third layer of fact tables — **derived reach facts** —
materialised at ETL refresh, in addition to raw ABS facts and
bridge/junction tables. Four new classes:

- `DeviceReachSalPopulation` — per `(sddId, censusYear)`, aggregating
  `AbsSalPopulation` via `EstAbsSuburbsInRange`
- `DeviceReachSalSubpopulation` — per `(sddId, censusYear,
  subpopDimension, subpopValue)`, aggregating `AbsSalSubpopulation`
- `DeviceReachLgaPopulation` — per `(sddId, year)`, aggregating
  `AbsLgaPopulation` via `EstLgaInRange`
- `DeviceReachLgaSubpopulation` — per `(sddId, year, subpopDimension,
  subpopValue)`, aggregating `AbsLgaSubpopulation`

Conventions adopted:

1. **`«derived»` UML stereotype** distinguishes these tables from raw
   source-loaded tables in the schema diagram.
2. **`est*` column prefix** on every aggregated measure (e.g.
   `estTotalPopulation`, `estCount`, `estPercentage`,
   `estPopWeightedMedianAge`). This makes it impossible for a reader
   to forget these are coverage-weighted estimates rather than measured
   ABS values.
3. **Population-weighted approximation for medians** — exact
   median-of-medians is not computable from aggregates; the
   approximation is documented as `estPopWeightedMedian*` to signal
   the method.
4. **Additive measures** (counts, populations) are computed faithfully
   as `SUM(value × coverage_pct/100)`; ratios are recomputed from
   estimated counts post-aggregation.
5. **Auxiliary columns** for analytical interpretability:
   - `salCount` / `lgaCount` — number of regions contributing to the
     aggregate
   - `fragmentationIndex` on the LGA reach table —
     `1 - maxReachShare`, surfacing whether the device's reach is
     concentrated in one LGA or fragmented across many marginal LGAs
   - `isReachFragmented` — boolean derived from fragmentationIndex
     against a documented threshold
6. **Inheritance via an abstract `ReachPopulationClass`** — the four
   concrete reach tables share an abstract parent that carries the
   common `sddId: BIGINT {PK, FK}` declaration, the shared
   documentation, and the `«derived»` stereotype. The four
   subclasses declare only their distinguishing temporal/subpop
   keys and their specific `est*` measures. See ADR-0022 for the
   inheritance design rationale. The physical DDL still produces
   four independent tables; the inheritance is a conceptual
   compression at the UML level.
   *Added in v1.0.7 (2026-05-13).*
7. **`«derive»` dependency arrows** explicitly link each concrete
   reach table to its corresponding source `Abs*` table. These
   are dashed arrows (`lt=<.`) with the `«derive»` stereotype,
   distinct from the solid FK relation lines that carry
   multiplicity. The `«derive»` arrow communicates ETL provenance
   ("this is computed from that at refresh"); the FK relation
   communicates query-time navigation ("rows join via this key").
   See ADR-0017 §6 for the broader notational convention.
   *Added in v1.0.7 (2026-05-13).*

Alternatives considered:

- **Compute at query time**: rejected per the latency concern.
  Multi-table weighted joins are too slow for Power BI dashboards.
- **Use Power BI's own caching / aggregations table feature**: viable
  but couples the architecture to Power BI specifics; the validator
  and any future consumer (e.g. an API) would still need to compute
  on demand. Materialising in the mart is consumer-agnostic.
- **Materialise virtual views in DuckDB**: DuckDB does not currently
  support automatic incremental materialisation. With full reload,
  the cost of computing fresh on each refresh is acceptable, so
  manual materialisation as tables is simpler.

## Consequences

- **Positive**:
  - Power BI queries against per-device demographics become
    single-table reads — no joins, no aggregations.
  - Latency: ~10–50 ms per row read versus hundreds of milliseconds
    for the equivalent computed aggregation.
  - Validator and future API consumers see the same pre-computed
    facts; estimation methodology lives in one place (ETL).
  - The `«derived»` stereotype + `est*` column prefix make
    provenance unambiguous to any consumer.
  - `fragmentationIndex` exposes the aggregate-level conflict
    character (concentrated vs fragmented reach) as a queryable
    column.
- **Negative**:
  - Storage cost. `DeviceReachLgaSubpopulation` is the largest:
    ~100k devices × ~10 years × ~30 dimensions × ~10 values
    ≈ 300M rows. Manageable in DuckDB/Parquet but a meaningful
    fraction of the mart's footprint.
  - ETL time increase. Estimated ~5–15 min added to daily refresh.
    Acceptable within the 04:00 window.
  - Medians are approximated — `estPopWeightedMedianAge` is not the
    true median of all reached individuals' ages, but a
    population-weighted mean of regional medians. Documented in
    the data dictionary.
  - When ABS data or coverage geometry changes, all derived facts
    must be regenerated. Trivial with full reload; would be a
    significant complication under incremental ETL.
- **Trigger to revisit**:
  - If incremental ETL is ever adopted, the materialised-reach
    pattern needs explicit dependency tracking between
    `EstAbsSuburbsInRange` / `EstLgaInRange` updates and the
    derived tables.
  - If query latency stops being a constraint (e.g., a cached
    semantic layer in front of DuckDB), the derived tables could
    be replaced with views.
  - If median-approximation methodology proves too coarse,
    consider switching to Mesh Block-derived population
    weighting (which gives finer sub-LGA distribution and
    enables better-than-uniform median estimates).
  - If `fragmentationIndex` analysis reveals that the
    high-fragmentation case warrants different treatment (e.g.,
    flagging devices for manual review), promote it from an
    informational column to a downstream gate condition.
