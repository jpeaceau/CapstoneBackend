# ADR-0005: Drop Access_ID and NotesClass family

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

ACMA's broadcast `.mdb` source includes an `Access_ID` field that uniquely
identifies installation-level configurations of a licence (e.g., AM
day/night pairs, alternative transmitters), plus four user-notes tables
(`User_advnotes_licence`, `User_speccond_licence`, `User_advnotes_tech_spec`,
`User_speccond_tech_spec`) carrying ACMA-issued advisory notes and special
conditions per installation. These add a layer of structural complexity
that does not map cleanly to CBF's analytical use cases (applicant
verification, sector outreach, coverage estimation).

## Decision

Drop `Access_ID` from the mart entirely, along with the four `User_*` notes
tables. Use `Access_ID` only as a transient discriminator at the conform
layer for deduplicating multi-installation Licence rows (e.g., AM Day/Night
configurations), then discard it. The notes tables are not propagated past
staging.

Alternatives considered:

- Retain `Access_ID` and the notes tables for compliance verification:
  rejected because the notes carry regulatory annotations, not data that
  helps verify applicant claims about funding-eligible activity.
- Keep `Access_ID` as a column but drop the notes tables: rejected because
  `Access_ID` has no analytical value once installation-level deduplication
  is done.

## Consequences

- **Positive**:
  - Schema simplification — four tables and one identifier column removed.
  - Reduces ETL complexity and storage.
- **Negative**:
  - Surfacing ACMA regulatory conditions per licence ("what advisory notes
    apply?") becomes a v2 feature requiring re-promotion of `Access_ID`
    and the notes tables.
  - AM Day/Night pair distinctions are collapsed during deduplication;
    consumers cannot inspect both installations.
- **Trigger to revisit**:
  - If CBF needs to surface ACMA regulatory conditions per licence for
    audit or compliance purposes.
  - If AM Day/Night pair distinctions become analytically relevant
    (e.g., differential coverage analysis).
