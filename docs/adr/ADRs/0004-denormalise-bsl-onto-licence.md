# ADR-0004: Denormalise BSL attributes onto Licence

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

ACMA's source schema separates Broadcasting Service Licence (BSL) attributes
into a dedicated `bsl` table linked from Licence via `bsl_no`. For analytical
work, the broadcasting-specific attributes (`region_category`,
`community_interest`, `on_air_id`) are queried alongside Licence almost every
time. Keeping them in a separate table introduces a JOIN to every
broadcasting query.

Additionally, the BSL ↔ Licence relationship is conceptually 1-to-many (one
BSL service with multiple apparatus translators), but each apparatus row
inherits the same parent BSL attributes — making the separation purely a
storage artefact rather than a semantic distinction.

## Decision

Denormalise the three BSL attributes (`region_category`, `community_interest`,
`on_air_id`) directly onto Licence at the conform-layer ETL. Drop both the
`bsl_no` FK column and the `bsl` table itself from the mart. Apparatus
translator rows inherit the parent BSL's attributes via copy during the ETL.

Alternatives considered:

- Retain `bsl` as a separate table with FK relationship: cleanest 3NF form
  but introduces JOIN overhead on every broadcasting query.
- BSL_extension table keyed by `licence_no`: keeps separation but provides
  no analytical advantage over inline denormalisation.

## Consequences

- **Positive**:
  - No JOIN needed for BSL attributes on broadcasting queries.
  - Eliminates one entity from the schema (the `bsl` table itself).
  - Power BI semantic model is simpler.
- **Negative**:
  - Three nullable columns added to Licence (NULL for non-broadcasting
    licences, which are the majority).
  - ETL conform layer must propagate parent BSL attributes to all
    apparatus-translator rows.
- **Trigger to revisit**:
  - If broadcasting-specific attributes proliferate beyond a handful of
    fields, normalisation may become beneficial.
  - If OLTP-style writes against BSL become required (the project is
    analytical-only today).
