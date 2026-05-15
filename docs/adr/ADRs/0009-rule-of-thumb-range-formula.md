# ADR-0009: Rule-of-thumb range formula; defer propagation modelling

## Status

Accepted

## Date

Decided: 2026-05-08

## Context

Per-site estimated coverage range is needed for the spatial reach
analysis (which suburbs a transmitter covers). Rigorous propagation
modelling (ITU-R P.1546 / P.1812, SPLAT! or commercial tools) requires
terrain DEM, antenna pattern, and substantial setup — a body of work
disproportionate to CBF's analytical use case. CBF separately conducts
survey work for refined coverage data when needed.

## Decision

Use a simple rule-of-thumb formula relating EIRP, frequency band, and
antenna height to estimated range. Accept ±30% accuracy on flat terrain
as the working precision for dashboard tooltips and reach approximations.
Defer rigorous propagation modelling.

Alternatives considered:

- Full ITU-R P.1546 propagation modelling: high implementation cost;
  requires terrain DEM and significant validation.
- Use ACMA's published coverage layers directly: not consistently
  available for all broadcaster types in current ACMA datasets.
- No range estimate (suburb membership only via site lat/lon): loses
  the reach-radius dimension CBF analysts value.

## Consequences

- **Positive**:
  - Simple, reproducible; runs in milliseconds per site.
  - Suitable for tooltip-grade accuracy in dashboards.
  - No external dependencies (no DEM, no antenna-pattern data needed).
- **Negative**:
  - Inaccurate in mountainous terrain (Australia is mostly flat, so
    tolerable, but edge cases exist).
  - Doesn't account for antenna directivity, polarisation, or terrain
    obstruction.
  - Not suitable for engineering decisions (broadcaster equipment
    purchases, etc.).
- **Trigger to revisit**:
  - If CBF needs range estimates to drive engineering decisions or
    survey validation.
  - If terrain DEM and propagation libraries become more accessible
    (e.g., cloud-hosted services).
  - If CBF survey data becomes available for tighter validation /
    calibration of the rule-of-thumb.
