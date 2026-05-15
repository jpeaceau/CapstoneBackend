# ADR-0008: ClientBSLFlags as extension table

## Status

Accepted

## Date

Decided: 2026-05-09

## Context

Aggregated broadcasting characterisation flags (`isChristian`, `isMuslim`,
`isMetro`, `isSuburban`, `isRegional`, `isRemote`, etc.) are derived per
Client by aggregating across the broadcasting licences they hold. These
flags apply only to clients holding broadcasting licences, which is a
small minority of all clients in the master DB.

Including them as nullable columns on Client would clutter the table with
columns that are NULL for the majority of rows. Aggregating on-demand at
query time would force the same JOIN-and-aggregate pattern across every
analytical query that uses these flags.

## Decision

Create a `ClientBSLFlags` extension table sharing `client_no` as both PK
and FK to Client. Only clients holding at least one broadcasting licence
get a row. ETL conform-layer derives the flags by aggregating across the
client's licences.

Alternatives considered:

- Inline as nullable columns on Client: pollutes the dimension for non-
  broadcasting clients.
- Single-table inheritance with discriminator: introduces complexity
  without analytical benefit at this scale.
- Compute on-demand via a view: forces every query to re-aggregate;
  defeats the analytical purpose.

## Consequences

- **Positive**:
  - Client dimension stays clean and focused on identity attributes.
  - Flags exist only where they have meaning; consumers know absence
    means "no broadcasting activity recorded".
  - Easy to derive at ETL via per-client aggregation.
- **Negative**:
  - Requires LEFT JOIN for queries that need both client identity and
    flags together.
  - One extra table to maintain (sharing PK avoids referential complexity).
- **Trigger to revisit**:
  - If most clients become broadcasting clients (inverts the sparsity
    rationale).
  - If the flag set grows large enough that storage compression
    differences between integrated and extension layouts matter.
