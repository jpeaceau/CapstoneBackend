# ADR-0006: Use UNDEFINED sentinel rather than NULL for primary_sal_code

## Status

Accepted

## Date

Decided: 2026-05-10

## Context

Every broadcast site has a `primary_sal_code` identifying its host suburb
(ABS Statistical Area Level — Suburb/Locality). The vast majority of sites
resolve cleanly via point-in-polygon against the SAL gazetteer. A tiny
fraction (offshore, Antarctic, or invalid-coordinate cases) cannot be
mapped. The schema needs to handle these edge cases without conflating
"unmapped" with "missing data".

ACMA itself uses an explicit "Undefined" value in its `REGION_CATEGORY`
field for similar cases, establishing a precedent for sentinel-value
representation.

## Decision

Add a synthetic row to the `abs_suburb` table with `sal_code = 'UNDEFINED'`.
Edge-case sites reference this sentinel rather than NULL. The
`primary_sal_code` column on DeviceDetails remains `NOT NULL`.

Alternatives considered:

- Allow NULL on `primary_sal_code`: standard but conflates "out of scope"
  with "data missing"; complicates Power BI handling.
- Separate `is_undefined` boolean flag: introduces a redundant column
  and a check pattern (`is_undefined OR sal_code IS NOT NULL`).

## Consequences

- **Positive**:
  - Preserves `NOT NULL` constraint — every site has a valid `sal_code`.
  - Explicit "out of scope" semantics; distinguished from genuinely
    missing data.
  - Consistent with ACMA's own "Undefined" sentinel convention.
  - Cleaner Power BI handling — slicers and joins work uniformly.
- **Negative**:
  - One synthetic row in `abs_suburb` that downstream consumers may need
    to filter when querying real suburbs.
  - Validator must explicitly check for `'UNDEFINED'` rather than NULL.
- **Trigger to revisit**:
  - If the proportion of `UNDEFINED`-coded sites exceeds ~5% (suggests
    upstream data-quality issue worth investigating).
  - If finer-grained edge-case categorisation is needed (e.g., separate
    sentinels for offshore vs invalid-coordinates).
