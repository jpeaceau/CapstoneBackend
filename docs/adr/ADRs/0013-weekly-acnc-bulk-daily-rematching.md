# ADR-0013: Weekly ACNC bulk + daily re-matching

## Status

Accepted

## Date

Decided: 2026-05-10

## Context

ACNC publishes its Charity Register bulk update weekly; ACMA data
refreshes daily. CBF applicants are cross-referenced against both
sources via ABN. The two cadences need to be reconciled: ACNC source
freshness is weekly, but ACMA-side data (and therefore the cross-match
results) changes daily.

ACNC also exposes a per-ABN lookup API which could be used for
on-demand verification. ABN counts in scope are small (low hundreds for
community broadcasters), so API per-applicant lookup is feasible — but
adds latency and complexity vs bulk processing.

## Decision

Download the ACNC bulk register once weekly. Run the cross-matching
step daily as part of the standard ETL, against the latest ACMA data
and the cached ACNC bulk. ACNC-derived flags on `ClientBSLFlags` (and
related tables) recompute daily even though the ACNC source itself only
changes weekly.

Alternatives considered:

- Sync ACNC and ACMA refreshes (both weekly): loses daily currency
  for matched flags.
- Use ACNC API for per-applicant lookups: adds runtime latency and
  external-service dependency; over-fetches relative to bulk.
- Bulk daily ACNC refresh: over-fetches; ACNC data doesn't change
  daily, so most refreshes are wasted work.

## Consequences

- **Positive**:
  - Daily refresh keeps cross-matched flags current with ACMA changes.
  - Weekly ACNC bulk avoids over-fetching when source data is stable.
  - No external-service runtime dependency.
- **Negative**:
  - ACNC data may be up to ~7 days stale relative to the live ACNC
    register.
  - Daily cross-matching against a weekly source adds compute, though
    the work is minimal at this data scale.
- **Trigger to revisit**:
  - If ACNC data becomes time-sensitive (e.g., for compliance flags
    that change frequently).
  - If API-based per-applicant lookups become more cost-effective
    (e.g., bulk file moves behind authentication, or scale shifts).
  - If ACNC moves to a different publication cadence.
