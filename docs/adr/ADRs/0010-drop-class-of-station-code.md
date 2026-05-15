# ADR-0010: Drop CLASS_OF_STATION_CODE in favour of frequency_type

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

ACMA's `CLASS_OF_STATION_CODE` field categorises transmitters by station
type, with values that overlap with band-derived classification
(AM/FM/DAB+/DTV). Empirically the field is sparsely populated for
community broadcasters and inconsistent in coding conventions across
licence types. A derived `frequency_type` literal field (see ADR-0016)
provides a cleaner, deterministic categorical attribute.

## Decision

Drop `CLASS_OF_STATION_CODE` from the mart. Use the derived
`frequency_type` literal as the primary band classifier on DeviceDetails.

Alternatives considered:

- Retain both fields for cross-validation: useful only if both are
  reliable; `CLASS_OF_STATION_CODE` is not.
- Retain `CLASS_OF_STATION_CODE` and skip `frequency_type`: relies on
  the unreliable source field rather than the deterministic derivation.

## Consequences

- **Positive**:
  - Eliminates a sparse, inconsistently-populated source field.
  - `frequency_type` is always populated and reproducibly derived.
  - One less column to track and document.
- **Negative**:
  - ACMA's own classification is not available as a cross-check
    (acceptable because it's unreliable in the source).
- **Trigger to revisit**:
  - If `CLASS_OF_STATION_CODE` becomes reliably populated in future
    ACMA refreshes.
  - If band-overlapping types (e.g., low-power FM vs. narrowcast FM)
    become analytically relevant beyond what `frequency_type` captures.
