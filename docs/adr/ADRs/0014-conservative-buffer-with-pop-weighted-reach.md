# ADR-0014: Conservative buffer with population-weighted suburb reach

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

For each broadcasting site, downstream analysis needs to identify which
suburbs the transmitter covers and how strongly. A naive approach
(full estimated-range circle, area-only weighting) over-reports edge
coverage and ignores population distribution within suburbs. A more
honest approach applies a conservative buffer to the estimated range
and weights by actual population in each intersected suburb.

## Decision

For each site, construct a circular buffer at 70% of the estimated
range (the conservative multiplier). Intersect with SAL polygons. For
each (site, SAL) pair, compute:

- `coverage_pct`: the fraction of the SAL's area covered by the buffer.
- `covered_population`: ABS Mesh Block ERP data summed across the
  covered portion of the SAL.

Filter to rows where `coverage_pct ≥ 20%` to keep the
`EstAbsSuburbsInRange` table at manageable size and exclude marginal
coverage.

Alternatives considered:

- Unweighted area-only coverage: ignores population distribution; a
  big sparsely-populated SAL contributes the same as a small densely-
  populated one.
- Full estimated range without conservatism: over-reports edge coverage
  where rule-of-thumb formula is least accurate.
- Exact polygon-polygon intersection without weighting: same problem
  as area-only.

## Consequences

- **Positive**:
  - Honest conservatism — biases toward under-reporting rather than
    over-claiming reach.
  - Population weighting reflects audience implications, which is what
    CBF actually cares about.
  - 20% threshold keeps the table size manageable (~10× smaller than
    no threshold).
- **Negative**:
  - Conservative bias under-reports legitimate edge coverage.
  - Requires ABS Mesh Block population data, not just SAL boundaries.
  - 20% threshold is a tunable parameter — value chosen by judgment,
    not from observed data.
- **Trigger to revisit**:
  - If CBF survey coverage data becomes available and indicates the
    70% multiplier is too aggressive or too conservative.
  - If population weighting introduces unexpected bias (e.g., toward
    metro suburbs at the expense of regional ones).
  - If the 20% threshold proves too inclusive (table size becomes
    a query-performance concern) or too exclusive (analytically
    interesting edges are dropped).
