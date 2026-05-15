# ADR-0003: Daily full-reload strategy

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

The ACMA, ACNC, and ABS sources update on daily, weekly, and multi-year
cadences respectively. CBF applicant data arrives ad-hoc throughout the day.
A refresh strategy is needed that handles the different cadences without
introducing operational complexity disproportionate to the data scale
(~200k rows in the master DB).

## Decision

A full daily reload at 04:00 AEST was chosen, using an atomic-swap pattern
(load into shadow tables, validate, rename on success). A 00:01 daily
`--skip-fetch` recompute updates date-dependent derived fields (e.g.
`is_active`) without re-fetching source data. A manual refresh option is
also exposed via the CLI for same-day data arrivals.

Alternatives considered:

- Incremental ETL (row-level hash-diff): adds diff-logic complexity not
  justified at CBF's data scale.
- CDC / change-stream capture: unnecessary because ACMA publishes daily
  bulk snapshots, not change streams.

## Consequences

- **Positive**:
  - Predictable, dense refresh cadence; easier to maintain than incremental.
  - Atomic swap means a failed refresh leaves the previous day's data
    intact for Power BI.
  - Daily recompute keeps date-dependent flags correct across midnight
    rollover.
- **Negative**:
  - Data arrivals during the day (CBF applicants, occasional ACNC bumps,
    ABS releases) don't appear in the master DB until either the 04:00
    refresh or a manual refresh is triggered.
  - Streaming-style updates are not supported (acceptable: none of the
    current sources stream data).
- **Trigger to revisit**:
  - If new data sources that stream data are added in any meaningful way.
  - If data volume grows beyond ~10× current scale and full reload becomes
    prohibitively slow.
  - If sub-daily refresh cadence is required (e.g. for time-sensitive
    applicant validation).
