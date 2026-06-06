# ADR-0024: Standardise ACMA Licence Numbering

## Status

Accepted

## Date

Decided: 2026-06-07

## Context

ACMA license numbers in the Spectra RRL database often include a suffix (e.g., `/1`, `/2`) representing different technical iterations or concurrent assignments (versions) under a master license. Joining the `Licence` table to the `DeviceDetails` (Transmitter) table using only the base number results in Cartesian products and incorrect data linkage, as a transmitter belongs to a specific technical version.

Initial attempts to strip the suffix for joining caused data duplication and loss of version granularity.

## Decision

We decided to:
1.  **Use the full ACMA identifier** (e.g., `12345/1` or `12345`) as the primary key (`licence_no`) in the `Licence` table and as the foreign key in the `DeviceDetails` table.
2.  **Add helper columns** to both tables to facilitate reporting and station-level aggregation:
    *   `base_licence_no`: The numeric identifier before the slash.
    *   `sublicense_index`: The numeric iteration after the slash.
3.  **Default the sublicense index to `1`** when no suffix is present in the source data. This ensures 100% population of the numeric index field for Power BI and other analytical tools.

## Consequences

- **Positive**: Clean 1:N joins between Licenses and Transmitters; accurate tracking of technical versions; easy station-level grouping via `base_licence_no`.
- **Negative**: Increased storage (negligible) for redundant helper columns.
- **Neutral**: Users must remember to join on the full `licence_no` rather than the base number.
- **Trigger to revisit**: If ACMA changes their suffixing convention (e.g., alphanumeric suffixes).
