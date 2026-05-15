# ADR-0011: Collapse small lookups to literal fields with CHECK

## Status

Accepted

## Date

Decided: 2026-05-08

## Context

ACMA's source schema includes many small enumeration-like lookup tables
(`CLIENT_TYPE`, `FEE_STATUS`, `INDUSTRY_CAT`, `LICENCE_STATUS`,
`NATURE_OF_SERVICE`, etc.), each containing 5–20 rows. For an analytical
mart targeted at Power BI and SQL-driven consumers, these introduce JOIN
overhead disproportionate to their value — every query that wants the
human-readable name pays a JOIN cost.

## Decision

Collapse small enumeration-like lookups to literal text fields on their
parent tables. Use `CHECK` constraints (where the source values are
stable) to enforce the permitted value set. Store the literal name
(e.g., `'Company'`) rather than the source code, so analysts see
readable values immediately.

Alternatives considered:

- Retain lookup tables as proper dimensions with FK relationships:
  3NF-clean but introduces JOIN overhead.
- Use foreign-key codes with separate reference tables: same as above.

## Consequences

- **Positive**:
  - Power BI users see literal labels directly without configuring
    relationships.
  - Fewer tables in the schema; fewer JOINs in analytical queries.
  - Self-documenting at query time — readers don't need to know
    lookup codes.
- **Negative**:
  - Schema changes (e.g., a new `CLIENT_TYPE` value) require updating
    CHECK constraints and possibly downstream consumer code.
  - Lookup semantics (codes, descriptions, additional metadata) are
    lost; only the display name survives.
- **Trigger to revisit**:
  - If lookup-table additions become frequent enough that CHECK-constraint
    maintenance is burdensome.
  - If cross-source lookups need standardisation across multiple data
    sources.
  - If lookup metadata beyond the display name (e.g., sort order,
    grouping) becomes analytically relevant.
