# ADR-0007: SAL-LGA junction with separate LGARegion dimension

## Status

Accepted

## Date

Decided: 2026-05-10

## Context

ABS publishes suburb-level (SAL) and council-level (LGA) geographic units.
Most SALs sit entirely within one LGA, but approximately 2% span multiple
LGAs (coastal areas, council-boundary regions). The schema needs to capture
this M:N edge case honestly and provide a stable home for LGA-level
demographic tables (AbsLgaPopulation, AbsLgaSubpopulation).

## Decision

Use two related entities:

- `SalLgaConcordance` (junction): composite PK of `(sal_code, lga_code)`
  with an `area_weight_pct` column capturing the proportional split for
  multi-LGA SALs.
- `LGARegion` (dimension): PK `lga_code` plus name and state. LGA-level
  demographic tables attach here via `lga_code`.

Alternatives considered:

- Single concordance table with composite PK only (no separate dimension):
  cleaner but provides no anchor for LGA-grain demographics.
- Flat `lga_code` attribute on `abs_suburb`: simplest, but loses the M:N
  edge case for ~2% of SALs and inflates the analytical error for those.

## Consequences

- **Positive**:
  - Handles the 2% multi-LGA SAL cases honestly with area weighting.
  - `LGARegion` provides a clean home for demographic dimension tables.
  - Standard dimensional pattern (dimension + bridge).
- **Negative**:
  - Two tables to maintain instead of one flat lookup.
  - Slight query overhead from the junction join for LGA-level rollups.
- **Trigger to revisit**:
  - If ABS retires multi-LGA SALs (concordance becomes 1:1 — junction
    could collapse to a flat attribute).
  - If demographic data shifts to SAL-grain natively (LGA dimension
    becomes less useful).
