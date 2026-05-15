# ADR-0012: FK on the many side; no junction for 1:N relationships

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

Several relationships in the schema are 1-to-many: Client to Licence,
Licence to DeviceDetails, and so on. Junction tables are sometimes
introduced for 1:N relationships under the mistaken assumption that
they provide future-proofing or clarity, but they add complexity and
storage without analytical benefit in the 1:N case.

## Decision

Use a simple foreign key on the "many" side for all 1:N relationships.
Reserve junction tables exclusively for genuine many-to-many
relationships (e.g., `DeviceDetails ↔ ABSSuburb` via
`EstAbsSuburbsInRange`).

Alternatives considered:

- Use junction tables uniformly for all relationships: defends against
  hypothetical future cardinality changes but introduces unnecessary
  storage and JOIN overhead now.
- Use inline IDs (denormalised one-side onto the other): loses
  referential integrity guarantees.

## Consequences

- **Positive**:
  - Cleaner schema with fewer tables.
  - Standard relational pattern that any consumer will recognise.
  - Referential integrity enforced via FK constraints.
- **Negative**:
  - Identifying 1:N vs M:N correctly during design becomes important;
    misclassification requires migration to fix.
  - If a 1:N relationship later becomes M:N, the schema must be
    refactored to introduce a junction table.
- **Trigger to revisit**:
  - If a 1:N relationship in the schema becomes M:N (e.g., a Licence
    coming to be shared across multiple Clients, which would currently
    be a schema violation).
