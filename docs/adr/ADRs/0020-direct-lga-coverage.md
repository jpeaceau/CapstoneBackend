# ADR-0020: Direct LGA coverage with narrowed concordance role

## Status

Accepted

## Date

Decided: 2026-05-13

## Context

In the v1.0.4 schema, LGA-level coverage of a transmitter was derived
indirectly:

```
DeviceDetails
  → EstAbsSuburbsInRange  (range buffer ∩ SAL polygons)
  → SalLgaConcordance      (SAL ↔ LGA M:N with areaWeightPct)
  → LGARegion              (LGA dimension)
  → AbsLgaPopulation       (LGA Census facts)
```

This forced LGA-anchored queries to traverse the concordance, with
compound weighting (`areaWeightPct × coverage_pct`). It exposed the
SAL-LGA boundary conflict (some SALs span multiple LGAs) on the
coverage hot path, where it created two ongoing concerns:

1. **Double-counting risk**: Power BI consumers querying "what LGAs
   does this device reach?" had to either deduplicate via the
   concordance or accept that the concordance inflated row counts.
2. **Estimation compounding**: two weights multiplied together
   propagated uncertainty in a way that was hard to audit.

LGA polygons are first-class ASGS boundaries. There is no
geographic reason the LGA coverage of a transmitter must be derived
from its SAL coverage — the range buffer can be intersected with LGA
polygons directly.

## Decision

Add a direct LGA coverage path:

1. **`EstLgaInRange`** — new bridge table at `(sddId, lgaCode)` grain,
   populated by directly intersecting the device's range buffer with
   LGA polygons. Equivalent operation to `EstAbsSuburbsInRange` but
   anchored on LGA boundaries.
2. **`DeviceDetails.primaryLgaCode`** — direct FK to `LGARegion`,
   resolving the device's host LGA from its geometry without
   concordance traversal. NOT NULL.
3. **`SalLgaConcordance` retains its M:N structure** but its role
   narrows to cold-path use cases only:
   - **Coverage gap analysis**: "Which suburbs within this LGA are
     not reached by any community broadcaster?" (set-difference query)
   - **Cross-level Census imputation**: estimating SAL-level values
     of LGA-only ABS measures (annual ERP, taxation income, SALM
     unemployment) — see ADR-0021 for the weighting method
   - **Data quality QA**: verifying SAL population aggregates against
     LGA ERP

LGA-anchored hot-path queries no longer traverse the concordance. The
concordance's hot-path responsibilities are extinguished.

Alternatives considered:

- **Keep concordance-only LGA coverage** (v1.0.4 schema): rejected
  for the double-counting and weight-compounding reasons above.
- **Replace concordance with 1:N `parentLgaCode` on `ABSSuburb`**:
  rejected (per ADR-0020 / ADR-0021 discussion) because ~5–10% of
  SALs span LGA boundaries; collapsing to a single dominant LGA per
  SAL loses spillover precision that the cold-path bridge queries
  (gap analysis, imputation) need.
- **Compute LGA coverage from Mesh Block aggregation**: more precise
  than direct LGA intersection (avoids uniform-density assumption
  within LGAs) but requires loading ~358k Mesh Block polygons.
  Deferred to v2 as a precision enhancement if the direct-polygon
  approximation proves inadequate.

## Consequences

- **Positive**:
  - LGA-anchored hot-path queries use a single coverage table
    (`EstLgaInRange`) with a single weight (`coverage_pct`) — no
    compounding.
  - `DeviceReachLgaPopulation` and `DeviceReachLgaSubpopulation`
    (per ADR-0019) compute cleanly from `EstLgaInRange` ⋈
    `AbsLga*` with one weighting factor.
  - SAL-LGA boundary conflict is contained to the concordance,
    which is now only consulted on the cold path where the
    conflict's resolution is genuinely needed.
  - LGA-anchored star schema is independent and clean — Power BI's
    model view will render it without bridge ambiguity.
  - `primaryLgaCode` gives a O(1) lookup for "this device's host
    LGA" without any join through the concordance.
- **Negative**:
  - Two coverage intersection operations at ETL (range × SAL and
    range × LGA) instead of one. Modest cost; geometry intersection
    is parallelisable.
  - Slight loss of within-LGA population density precision compared
    to going through Mesh Block (the uniform-density assumption
    applies when computing populations reached within an LGA).
    Acceptable for v1; revisit if precision-sensitive analysis
    emerges.
  - Two coverage tables to maintain and document.
  - Apparent redundancy: a consumer might assume `EstLgaInRange`
    should be derivable from `EstAbsSuburbsInRange` and be
    surprised to find them computed independently. Documented in
    the data dictionary.
- **Trigger to revisit**:
  - If Mesh Block-derived coverage becomes available, replace both
    direct intersections with Mesh Block aggregation (Mesh Block
    population × parent SAL × parent LGA) for full precision.
  - If the cold-path bridge queries (gap analysis, imputation,
    QA) prove unused after 6–12 months of operation, consider
    dropping the concordance and accepting 1:N dominant-LGA
    assignment.
  - If a consumer reports inconsistency between
    `EstAbsSuburbsInRange`-derived LGA aggregates and
    `EstLgaInRange` aggregates (they will differ at the margins
    due to polygon-edge effects), document the expected
    divergence rather than try to reconcile.
