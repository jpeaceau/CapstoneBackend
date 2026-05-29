# ADR-0016: Use source declarations to discriminate broadcasting type

## Status

Accepted

## Date

Decided: 2026-05-28

## Context

Each broadcasting transmitter has a band type (AM, FM, DAB+, DTV-VHF,
DTV-UHF, etc.) that downstream analysis needs to discriminate cleanly.
Originally, we planned to use the transmitter's frequency value to map this
deterministically based on Australian RF band allocations.

However, during data validation, it was discovered that relying solely on 
frequency logic is insufficient or problematic because some bands are shared 
and interpretation of the data fields (or the required metadata for range 
formulas) often depends on the source's intended Mode (e.g. FM, AM, DTV). 

Using the explicit `Mode` declaration from the broadcast `Tech_spec` 
database, and falling back to `CLASS_OF_STATION_CODE` from the Spectra 
`device_details` dataset, provides a much more robust baseline that accurately 
reflects the license type and intent of the transmitter.

## Decision

Derive a `frequency_type` literal field on DeviceDetails primarily using the
`Mode` field from the broadcast `Tech_spec` data:

- 'AM Radio' -> AM
- 'FM Radio' -> FM
- 'Digital Radio' -> DAB+
- 'Digital TV' -> DTV-VHF (if frequency < 300MHz) or DTV-UHF (if >= 300MHz)

Fallback to `CLASS_OF_STATION_CODE` from Spectra `device_details` if the `Mode` 
is unavailable. Use `frequency` only to discriminate sub-bands (like VHF vs UHF)
once the main type is known.

Alternatives considered:

- Use only frequency values: rejected due to ambiguous allocations and 
  data quality concerns requiring context from the actual service type.
- Drop `CLASS_OF_STATION_CODE` entirely: reverted partially. While sparse 
  for community broadcasters (which are covered by `Mode`), it serves as a 
  useful fallback for non-broadcast entries in Spectra.

## Consequences

- **Positive**:
  - Eliminates ambiguity in shared frequency bands (e.g., VHF Band III).
  - Explicitly leverages ACMA's own classification when available.
  - Aligns with the logic needed for the estimated effect range calculation,
    which relies on knowing the intended broadcasting mode.
- **Negative**:
  - Relies on string fields (`Mode` and `CLASS_OF_STATION_CODE`) which may 
    be sparsely populated or have inconsistent values requiring cleanup.
- **Trigger to revisit**:
  - If new Digital Radio or Digital TV modes are introduced to `Tech_spec` 
    that require additional string parsing.
