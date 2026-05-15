# ADR-0015: Merge cross-source Licence and DeviceDetails classes

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

ACMA exposes Licence and DeviceDetails data in two sources: the RRL
(Spectra) and the broadcast `.mdb`. The two overlap heavily but differ
in schema, granularity, and update cadence. Maintaining both as separate
classes downstream would force every analytical consumer to choose
which source to query and to handle reconciliation themselves.

## Decision

Merge each cross-source pair into a single class — one `Licence` table
and one `DeviceDetails` table in the mart. The ETL conform layer
reconciles differences by treating RRL as the primary source and
augmenting with fields available only in the broadcast `.mdb`.
Source-conflicting fields use RRL values. Source-specific fields are
preserved as their respective columns.

Alternatives considered:

- Maintain separate `Licence_RRL` and `Licence_Broadcast` tables in
  the mart: forces consumers to choose; ETL doesn't reconcile.
- Use one source exclusively (RRL only or `.mdb` only): loses
  information available only in the other source.
- Union without reconciliation: leaves duplicated rows with conflicting
  attributes; consumers must deduplicate.

## Consequences

- **Positive**:
  - Single source of truth per entity for downstream consumers.
  - Reconciliation logic lives in one place (ETL) rather than
    duplicated across queries.
  - Power BI and validator both consume the same merged class.
- **Negative**:
  - ETL must track source-specific fields and merge logic.
  - Approximately 100 cross-source orphans persist as snapshot
    misalignment (rows present in one source but not the other);
    these are visible in audit but flow through the merge with
    NULLs in the un-sourced columns.
  - Source priority decisions (RRL over `.mdb` for conflicts) are
    judgment calls that need to be documented in ETL specs.
- **Trigger to revisit**:
  - If ACMA consolidates the two sources upstream (eliminates the
    need to merge at all).
  - If cross-source orphans grow significantly and the merged class
    becomes hard to interpret.
  - If RRL ceases to be the canonical primary source.
