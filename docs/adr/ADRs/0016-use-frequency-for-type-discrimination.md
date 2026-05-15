# ADR-0016: Use frequency value to discriminate broadcasting type

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

Each broadcasting transmitter has a band type (AM, FM, DAB+, DTV-VHF,
DTV-UHF, etc.) that downstream analysis needs to discriminate cleanly.
Two source signals could provide this information:

- `CLASS_OF_STATION_CODE` (per ACMA's schema) — categorical, but sparsely
  populated and inconsistently coded across licence types (see ADR-0010
  for the decision to drop it).
- The transmitter's `frequency` value, which is always populated for any
  operational transmitter and which uniquely identifies the band via
  standard Australian RF allocations.

The frequency-derived path is more reliable and avoids depending on an
imperfect source classification.

## Decision

Derive a `frequency_type` literal field on DeviceDetails from the
`frequency` value via deterministic mapping based on Australian RF band
allocations:

- AM: 526.5 kHz – 1606.5 kHz
- FM: 87.5 MHz – 108 MHz
- DAB+: 174 MHz – 230 MHz (Band III, narrow bandwidth)
- DTV-VHF: 174 MHz – 230 MHz (Band III, wide bandwidth)
- DTV-UHF: 526 MHz – 820 MHz

Use `bandwidth` as a secondary discriminator to separate DAB+ from
DTV-VHF in the shared Band III range.

Alternatives considered:

- Use ACMA's `CLASS_OF_STATION_CODE`: rejected per ADR-0010 — sparsely
  populated and unreliable.
- Combine both fields with priority logic: introduces conditional
  complexity without consistent benefit.
- Leave the field uncomputed and let consumers derive on demand: forces
  every query to re-implement the band mapping.

## Consequences

- **Positive**:
  - 100% coverage — frequency is always populated on operational
    transmitters.
  - Deterministic and reproducible — same input always produces the
    same band classification.
  - No reliance on imperfect source-coded classification fields.
  - Computed once at ETL; downstream consumers query a literal field.
- **Negative**:
  - Band boundaries are hard-coded into the ETL — Australian regulatory
    changes to spectrum allocation would require corresponding ETL
    updates.
  - Bandwidth is sometimes ambiguous in the source data; DAB+ vs
    DTV-VHF disambiguation may need manual review for edge cases.
- **Trigger to revisit**:
  - If Australian regulators significantly restructure spectrum
    allocations.
  - If the bandwidth-based DAB+/DTV-VHF disambiguation becomes
    unreliable.
  - If new band types are introduced (e.g., new digital radio
    standards) that don't fit the current mapping.
