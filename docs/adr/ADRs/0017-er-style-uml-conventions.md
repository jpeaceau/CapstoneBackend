# ADR-0017: ER-style UML conventions for the schema diagram

## Status

Accepted

## Date

Decided: 2026-05-12

## Context

The schema diagram (`cbf_master_db_v1.0.3.uxf`) is the canonical visual
artefact of the data model. UML supports two valid representations for
relationships and nullability, and the conventions are typically bundled:

- **Formal UML / OMG-conformant**:
  - Junctions are drawn as *association classes*: a solid M:N line
    between two main classes with a dashed line dropping to the
    association class (which carries the relationship's attributes).
  - Attributes are NOT NULL by default; nullability is declared
    explicitly (`[0..1]` multiplicity on the attribute, or
    `{nullable}` constraint).
- **ER / data-engineering style** (crow's-foot, IDEF1X, Erwin, Power BI
  model view, dbdiagram.io, etc.):
  - Junctions are drawn as plain entities with two 1:N solid lines
    into their parents — the junction is a first-class table.
  - Columns are nullable by default; NOT NULL is declared explicitly,
    matching SQL DDL semantics.

The two conventions are technically independent but conventionally
paired. The primary consumer of this schema is Power BI, with a CLI
validator as the secondary consumer. Both audiences read schemas in
the ER tradition. The team is more fluent in data-engineering notation
than in formal OMG UML.

## Decision

Adopt ER-style conventions throughout the schema diagram and data
dictionary:

1. **Junctions are first-class entities**, drawn with two solid 1:N
   associations into their parent dimensions. No dashed association-class
   lines. Applies to `SalLgaConcordance` and `EstAbsSuburbsInRange`.
2. **Columns are nullable by default**. Mandatory columns are marked
   `{NOT NULL}` explicitly. `{PK}` already implies NOT NULL by SQL
   rule and is not double-marked.
3. **A `UMLNote` element in the diagram's top-left corner** documents
   the reading conventions, so the diagram is self-explanatory to a
   reader who arrives without context.
4. **Relation multiplicities remain authoritative for FK nullability**;
   the data dictionary remains authoritative for full type and
   constraint detail. The diagram communicates structure and
   cardinality, not the full constraint set.
5. **Explicit multiplicity labels on FK relation lines** are preferred
   over inferring cardinality from the `{FK}` marker alone. The `{FK}`
   marker declares the existence of a foreign key relationship by
   column-naming convention; the multiplicity labels (`m1`, `m2`) lock
   down the *cardinality* of that relationship. Where cardinality is
   non-obvious or where misreading could lead to incorrect query
   patterns (e.g. assuming an M:N is implied), the visual relation
   line with explicit multiplicities is the canonical authority.
   *Added in v1.0.7 (2026-05-13).*
6. **`«derive»` dependency arrows are distinct from FK relation lines.**
   `«derive»` arrows (dashed, with the stereotype label) communicate
   ETL-time provenance: "this derived table is computed from that
   source table at refresh." FK relation lines (solid, with
   multiplicity labels) communicate query-time navigation: "this row
   joins to that row." Both can coexist between the same pair of
   classes if appropriate (a derived class can both depend on a
   source for derivation and reference DeviceDetails via an FK). See
   ADR-0019 for the materialised reach pattern, which uses both.
   *Added in v1.0.7 (2026-05-13).*

Alternatives considered:

- **Formal UML association class with dashed line**: more rigorous in
  OMG conformance terms; correct UML for relationships-with-attributes
  (e.g., `areaWeightPct` on `SalLgaConcordance`). Rejected because
  Power BI model view and most ER tooling render plain 1:N pairs, and
  the team and downstream consumers read schemas in ER convention.
  Mixing styles would be more confusing than choosing one.
- **NOT NULL by default with explicit `{nullable}` markers**: the
  formal UML default. Rejected because it inverts SQL DDL semantics
  and confuses readers fluent in ER tooling. Carries no information
  advantage when the data dictionary is authoritative anyway.
- **No nullability markers at diagram level, deferred entirely to
  data dictionary**: simpler diagram, but loses the at-a-glance
  signal for mandatory structural fields (FKs, business identifiers,
  boolean flags with deterministic ETL-computed values).

## Consequences

- **Positive**:
  - Diagram conventions match Power BI's own model-view rendering;
    readers experience no translation cost.
  - Notation aligns with SQL DDL: `{NOT NULL}` in the diagram maps
    directly to a `NOT NULL` constraint in DDL, and unmarked columns
    map to nullable columns.
  - Junction tables are visible as first-class entities with their
    own attributes (`areaWeightPct`, etc.) and FKs, which is how
    they'll appear in DuckDB and Power BI anyway.
  - The legend in the diagram itself prevents misinterpretation by
    readers who default to formal UML conventions.
- **Negative**:
  - `{NOT NULL}` markers add visual noise. Mitigated by marking only
    structurally mandatory fields (FKs with `m=1`, business
    identifiers, deterministic flags) and leaving genuinely
    optional fields bare.
  - Class boxes are wider than they would be under NOT NULL-default
    convention, because the marker appears on most fields rather
    than only on the minority.
  - A reader trained exclusively in formal UML may initially read the
    diagram as if junctions were missing relationship metadata; the
    legend mitigates this.
- **Trigger to revisit**:
  - If the primary consumer changes from Power BI to a tool with
    different convention defaults (e.g., a UML-native modelling tool).
  - If the team's notational fluency shifts toward formal UML
    (unlikely given the analytical-reader audience).
  - If the diagram grows large enough that `{NOT NULL}` clutter
    becomes a legibility problem — at that point, consider moving
    nullability entirely to the data dictionary and removing the
    column-level markers.
