# ADR-0021: Piecewise threshold function for SAL-LGA area weighting

## Status

Accepted

## Date

Decided: 2026-05-13

## Context

`SalLgaConcordance` carries `areaWeightPct` — the fraction of a SAL's
area that falls within each LGA it intersects. This weight is computed
by geometric intersection of ABS-published SAL and LGA polygons.

Raw geometric intersection produces three classes of weight value
that warrant different operational treatment:

1. **Tiny slivers (e.g. < 5%)** — caused by polygon-edge mismatches
   between ABS's SAL and LGA boundary files. The SAL doesn't
   meaningfully belong to that LGA; the overlap is geometric noise.
   Treating these as real allocations inflates row counts in
   downstream queries and pollutes weighted aggregates with
   negligible contributions.
2. **Genuine fractional crossings (e.g. 5–85%)** — real boundary
   SALs that meaningfully span two or more LGAs. The fractional
   weight reflects actual geographic reality and should be honoured.
3. **Near-complete overlaps (e.g. ≥ 85%)** — the SAL is effectively
   entirely within one LGA, with the residual fraction explained by
   polygon-edge precision or minor boundary diffraction. Treating
   the partial allocation as fractional adds analytical noise without
   reflecting meaningful spatial reality.

The naive approach — store the raw weight and let consumers apply
their own thresholds — pushes operational complexity onto every
downstream query and makes the analytical surface inconsistent
across consumers.

## Decision

Apply a **three-band piecewise threshold function** at ETL refresh
to derive `areaWeightPctApplied` from `areaWeightPctRaw`:

```
                  ┌── 0           if rawPct < lowCutoff
applied(raw) =   ├── rawPct       if lowCutoff ≤ rawPct < highCutoff
                  └── 100          if rawPct ≥ highCutoff
```

Defaults (config-overridable):

- `lowCutoff = 5%`
- `highCutoff = 85%`

Both `areaWeightPctRaw` and `areaWeightPctApplied` are stored on
`SalLgaConcordance` as `NOT NULL` columns:

- `areaWeightPctRaw` — geometric truth, never altered
- `areaWeightPctApplied` — operational rule output, used in all
  downstream weighted aggregations and `«derived»` reach tables
  (ADR-0019)

This preserves auditability: an analyst examining any row can see
both the geometry-derived value and the rule-applied value. The
threshold logic is rerunnable on the raw value without source
reload.

Renormalisation: after applying the piecewise function, weights for
a given SAL no longer necessarily sum to 100% across its LGAs
(e.g., a SAL split 30/30/40 becomes 30/30/40 unchanged; a SAL split
4/4/92 becomes 0/0/100 — losing 8 percentage points; a SAL split
50/50 stays 50/50). The data dictionary documents this; aggregations
sensitive to weight conservation should normalise per-SAL before
summing.

Alternatives considered:

- **Hard threshold only** (filter below cutoff, keep all else as
  raw): rejected as asymmetric — keeps the residual noise at the
  high end where the SAL is effectively one-LGA.
- **Linear threshold only** (raw value passed through): rejected
  for the polygon-edge-noise and analytical-clutter reasons above.
- **Population-weighted threshold via Mesh Block**: more rigorous
  (would filter SALs whose populated portion is mostly in one LGA
  even if the area split looks 50/50) but requires Mesh Block
  data. Deferred to v2.
- **Per-state thresholds**: state-level polygon-edge quality differs
  (Tasmania's localities are more variable than NSW's, for
  example). Considered but rejected for v1 as premature
  optimisation; a single national threshold suffices until empirical
  evidence shows otherwise. The revisit trigger captures this case.

## Consequences

- **Positive**:
  - Downstream queries see a clean, operationally consistent
    weight column (`areaWeightPctApplied`) — no per-query
    threshold logic required.
  - Polygon-edge noise eliminated from analytical surfaces.
  - Near-complete-overlap SALs treated as single-LGA SALs in
    weighted aggregates, removing analytical clutter from
    `«derived»` reach tables.
  - Both raw and applied values stored — methodology fully
    auditable; can re-derive with different cutoffs without
    source reload.
  - Configurable defaults mean the operational rule is
    parameter-tunable as evidence accumulates.
- **Negative**:
  - Applied weights for a given SAL may not sum to 100% after
    threshold application (loses or gains small percentage points
    depending on the cutoff zones the underlying splits fall in).
    Documented but a real complication for any consumer expecting
    weight conservation.
  - Single national cutoff may be suboptimal where state-level
    polygon-edge quality differs. Mitigated by the configurability;
    captured in revisit trigger.
  - Adds a parameter to the ETL configuration surface area —
    `lowCutoff` and `highCutoff` defaults must be documented.
  - The 5%/85% defaults are judgement calls without empirical
    validation at v1; revisit once observed weight distributions
    inform tuning.
- **Trigger to revisit**:
  - If observed `areaWeightPctRaw` distributions reveal that the
    boundaries between bands are clustered in atypical ways
    (e.g., bimodal at 3% and 8%), retune cutoffs.
  - If state-level polygon-edge precision differs measurably,
    extend the threshold configuration to per-state values.
  - If population-weighted thresholding via Mesh Block becomes
    available, replace area-based thresholds with population-based
    thresholds (more rigorous, less sensitive to sparsely-populated
    boundary slivers).
  - If a downstream consumer reports surprising aggregate
    inconsistencies traceable to weight non-conservation,
    consider exposing a per-SAL renormalised view as a separate
    `«derived»` table.
