# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) following
[Michael Nygard's classic format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

## Why ADRs?

Decisions made during system design are valuable in their own right —
particularly the *why* behind each choice and the *alternatives considered*.
ADRs capture this context permanently so future maintainers don't have to
re-derive the reasoning or repeat past mistakes.

## Format

Each ADR follows this shape:

```markdown
# ADR-NNNN: <decision title>

## Status
Accepted | Proposed | Deprecated | Superseded by ADR-XXXX

## Date
Decided: YYYY-MM-DD

## Context
What problem are we solving? What constraints apply?

## Decision
What did we decide?

## Consequences
- Positive consequence
- Negative consequence / trade-off
- Conditions that would trigger revisiting this decision
```

## Conventions

- **Sequential numbering** with leading zeros (`0001`, `0002`, ...)
- **Lowercase hyphenated filenames**: `0007-use-undefined-sentinel.md`
- **Status** changes are amendments, not rewrites — keep the original record
- **Supersession** is explicit: mark old ADR as `Superseded by ADR-NNNN`,
  and reference the superseded ADR in the new one

## Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](ADRs/0001-use-duckdb-as-master-db.md) | Use DuckDB as master analytical database | Accepted |
| [0002](ADRs/0002-use-geoparquet-for-abs-spatial.md) | Use GeoParquet for ABS spatial | Accepted |
| [0003](ADRs/0003-daily-full-reload-strategy.md) | Daily full-reload strategy (not incremental) | Accepted |
| [0004](ADRs/0004-denormalise-bsl-onto-licence.md) | Denormalise BSL attributes onto Licence | Accepted |
| [0005](ADRs/0005-drop-access-id-and-notes-tables.md) | Drop Access_ID and NotesClass family | Accepted |
| [0006](ADRs/0006-undefined-sentinel-not-null.md) | Use UNDEFINED sentinel rather than NULL for primary_sal_code | Accepted |
| [0007](ADRs/0007-sal-lga-junction-with-dimension.md) | SAL-LGA junction with separate LGARegion dimension | Accepted |
| [0008](ADRs/0008-client-bsl-flags-extension-table.md) | ClientBSLFlags as extension table | Accepted |
| [0009](ADRs/0009-rule-of-thumb-range-formula.md) | Rule-of-thumb range formula; defer propagation modelling | Accepted |
| [0010](ADRs/0010-drop-class-of-station-code.md) | Drop CLASS_OF_STATION_CODE in favour of frequency_type | Accepted |
| [0011](ADRs/0011-collapse-lookups-to-literals.md) | Collapse small lookups to literal fields with CHECK | Accepted |
| [0012](ADRs/0012-fk-on-many-side-no-junction-for-1n.md) | FK on the many side; no junction for 1:N relationships | Accepted |
| [0013](ADRs/0013-weekly-acnc-bulk-daily-rematching.md) | Weekly ACNC bulk + daily re-matching | Accepted |
| [0014](ADRs/0014-conservative-buffer-with-pop-weighted-reach.md) | Conservative buffer with population-weighted suburb reach | Accepted |
| [0015](ADRs/0015-merge-licence-device-classes.md) | Merge cross-source Licence and DeviceDetails classes | Accepted |
| [0016](ADRs/0016-use-frequency-for-type-discrimination.md) | Use source declarations to discriminate broadcasting type | Accepted |
| [0017](ADRs/0017-er-style-uml-conventions.md) | ER-style UML conventions for the schema diagram | Accepted |
| [0018](ADRs/0018-dual-sal-lga-demographic-views.md) | Provide dual SAL and LGA demographic views | Accepted |
| [0019](ADRs/0019-materialised-reach-pattern.md) | Materialised reach pattern for per-device demographic aggregates | Accepted |
| [0020](ADRs/0020-direct-lga-coverage.md) | Direct LGA coverage with narrowed concordance role | Accepted |
| [0021](ADRs/0021-piecewise-threshold-area-weighting.md) | Piecewise threshold function for SAL-LGA area weighting | Accepted |
| [0022](ADRs/0022-abstract-class-reach-inheritance.md) | Abstract class for materialised reach pattern | Accepted |
| [0023](ADRs/0023-fact-grain-principle-and-concordance-independence.md) | Fact-grain principle and Concordance independence from facts | Accepted |
| [0024](ADRs/0024-standardise-acma-licence-numbering.md) | Standardise ACMA licence numbering and sublicense indexing | Accepted |

ADRs are individually backfilled as needed; see the template at
[`_template.md`](_template.md).
