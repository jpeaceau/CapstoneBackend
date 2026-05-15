# ADR-0022: Abstract class for materialised reach pattern

## Status

Accepted

## Date

Decided: 2026-05-13

## Context

ADR-0019 established four materialised reach tables —
`DeviceReachSalPopulation`, `DeviceReachSalSubpopulation`,
`DeviceReachLgaPopulation`, `DeviceReachLgaSubpopulation` — to provide
pre-aggregated per-device demographic figures for Power BI.

All four share substantial structural commonality:

- Same FK to `DeviceDetails` via `sddId`
- Same `«derived»` stereotype (materialised at ETL refresh)
- Same `est*` column-naming convention
- Same provenance pattern (sourced from a corresponding `Abs*` table via
  the relevant coverage junction)

In v1.0.5 these were modelled as four independent sibling classes,
each declaring `sddId: BIGINT {PK, FK}` and each carrying its own copy
of the materialisation/provenance documentation. As the diagram grew,
the redundancy became analytically noisy: a reader scanning four
classes saw the same `sddId` declaration four times, the same
"`est*` prefix = estimate" note four times, and four lines from
`DeviceDetails` (or four implicit relationships from the FK marker).

UML's standard mechanism for expressing this kind of commonality is
inheritance from an abstract parent.

## Decision

Introduce an abstract class `ReachPopulationClass` at the bottom of
the diagram as the common parent of the four concrete reach tables.

The abstract class carries:

- `sddId: BIGINT {PK, FK}` — declared once
- The shared documentation (materialised at refresh; sourced from
  `Abs*` tables; `est*` prefix convention; population-weighted median
  approximation)
- The `«derived»` stereotype

The four concrete subclasses declare only their distinguishing
attributes:

- `DeviceReachSalPopulation`: `censusYear {PK}` + SAL-specific `est*`
  measures + `salCount`
- `DeviceReachSalSubpopulation`: `censusYear {PK}`, `subpopDimension
  {PK}`, `subpopValue {PK}`, `estCount`, `estPercentage`
- `DeviceReachLgaPopulation`: `year {PK}` + LGA-specific `est*` measures
  + `lgaCount` + `fragmentationIndex` + `isReachFragmented`
- `DeviceReachLgaSubpopulation`: `year {PK}`, `subpopDimension {PK}`,
  `subpopValue {PK}`, `estCount`, `estPercentage`

Effective composite primary keys are formed by the inherited `sddId`
plus each subclass's declared `{PK}` attributes — for example,
`DeviceReachSalSubpopulation`'s PK is `(sddId, censusYear,
subpopDimension, subpopValue)`.

`DeviceDetails` connects to `ReachPopulationClass` via a single
relation declaring the cardinality `1 / 0..*` explicitly. This
captures the access pattern once at the abstract level and
inherits to all four concrete classes.

Alternatives considered:

- **Four independent sibling classes (v1.0.5 status quo)**: rejected.
  Visual noise from repeated `sddId` declarations and repeated
  documentation; obscures the architectural unity of the four
  materialised aggregates; requires four parallel relations from
  `DeviceDetails` instead of one inherited relation.
- **Single mega-table with sparse columns (e.g., a wide
  `DeviceReachAll` with all SAL+LGA × pop+subpop columns)**:
  rejected. Mixes incompatible grains (SAL Census year vs LGA annual
  year) and produces many NULL columns per row. Queries become
  filter-heavy and Power BI's model view loses its star-schema
  clarity.
- **Three layers (abstract → SAL/LGA intermediate → concrete)**:
  considered but rejected for v1. The additional layer adds
  diagrammatic complexity without enough payoff at four total
  concrete classes. Worth revisiting if more reach variants are
  added (e.g., a coverage-radius-weighted reach in addition to the
  area-weighted reach).

## Consequences

- **Positive**:
  - `sddId: BIGINT {PK, FK}` declared once at the parent; the
    inheritance arrow propagates it semantically.
  - All shared documentation lives in the parent's panel; future
    edits update one class instead of four.
  - The single `DeviceDetails → ReachPopulationClass` relation
    captures the access pattern unambiguously and conveys
    cardinality (`1 / 0..*`) for all four concrete tables at once.
  - The diagram visually communicates "these four tables are
    variations on a single pattern" rather than "these are four
    unrelated facts."
  - Power BI's auto-detected join graph still works — DDL declares
    `sddId` on each concrete table physically, so the model view
    sees four independent FK relations as expected.
- **Negative**:
  - Reader needs to trace the generalization arrow to see the full
    column set of each concrete class. Mitigated by the inheritance
    being visually adjacent (the four subclasses sit immediately
    above the abstract).
  - UML inheritance and physical DDL diverge: each concrete table
    DDL declares `sddId BIGINT NOT NULL` independently. The
    inheritance is a conceptual compression in the diagram only.
    The data dictionary is the authoritative reference for physical
    schema.
  - Data engineers less familiar with UML inheritance may
    initially miss the implicit `sddId` on concrete subclasses.
    Mitigated by the legend note (`«derived»` explanation) and the
    abstract class's documentation panel being directly visible.
- **Trigger to revisit**:
  - If the number of reach variants exceeds ~6, consider
    introducing intermediate layers (SAL-reach abstract, LGA-reach
    abstract) under `ReachPopulationClass`.
  - If a future reach table needs a grain other than `(sddId,
    temporal_key)` (e.g., per-licence or per-site instead of
    per-device), the abstract class's `sddId {PK, FK}` no longer
    fits and the inheritance would need restructuring.
  - If physical DDL convention adopts table inheritance (DuckDB
    does not currently support this), revisit whether the
    diagram's conceptual inheritance should become a literal
    physical inheritance.
