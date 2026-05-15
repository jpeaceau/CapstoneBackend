# DeviceDetails ↔ Tech_spec Join Strategy

This document captures the cross-source join strategy for merging the RRL
`device_details` table with the broadcast `.mdb`'s technical-specification
tables (`Tech_spec` plus the auxiliary `temporary_Licence`). It exists to lock
in the design decision before any ETL code is written, so the reasoning behind
the chosen pattern is transparent.

## Sources

| Source | Table | Rows | Role |
|---|---|---:|---|
| RRL | `device_details` | 2,114,653 | Anchor table — every transmitter, every licence type |
| RRL | (broadcast subset where `TECH_SPEC_ID` is populated) | 6,053 | The rows that benefit from cross-source enrichment |
| `.mdb` | `Tech_spec` | 5,940 (5,729 distinct after dedup) | Permanent broadcast tech specs |
| `.mdb` | `temporary_Licence` | 144 (142 distinct `Tech_Spec_ID`) | Temporary Community Broadcasting Licences (TCBLs) |
| `.mdb` | `tech_spec_ImportErrors` | 5 | Type-conversion error logs only — no recoverable data |

## Bridge keys

The cross-source key is `Tech_Spec_ID`, present in:

- RRL `device_details.TECH_SPEC_ID` (Text in source; cast to BIGINT in conform layer)
- `.mdb Tech_spec.Tech_Spec_ID` (BIGINT)
- `.mdb temporary_Licence.Tech_Spec_ID` (BIGINT)

Notes on key behaviour:

- The `Tech_Spec_ID` namespaces are **shared** between `Tech_spec` and
  `temporary_Licence` — i.e., a given `Tech_Spec_ID` belongs to one or the
  other, never both. The two tables are physically partitioned by licence
  type, not by tech-spec identity.
- RRL `TCS_ID` is **not** the same as `TECH_SPEC_ID`. Empirically only 4 of 32
  `.mdb` orphans coincidentally share a value with RRL `TCS_ID`. Treat as
  unrelated columns; do not use `TCS_ID` in the bridge.

## Required pre-processing

### `.mdb Tech_spec` deduplication

`Tech_spec` has **208 duplicate `Tech_Spec_ID` values** spanning 419 rows
(samples are exact-duplicate broadcast records — same site, frequency, date,
mode). Conform-layer dedup is required before joining:

```sql
CREATE OR REPLACE TABLE conform_tech_spec AS
SELECT *
FROM (
  SELECT *,
    ROW_NUMBER() OVER (
      PARTITION BY Tech_Spec_ID
      ORDER BY Date_Varied DESC NULLS LAST,
               Date_Determined DESC NULLS LAST
    ) AS rn
  FROM stage_tech_spec
)
WHERE rn = 1;
```

After dedup: 5,729 distinct rows. The dedup does **not** change orphan counts
because orphan detection is set-based, not row-count-based.

### `.mdb Licence` deduplication

`Licence` has 178 cases of one `Licence_No` mapping to multiple rows
(distinguished by `Access_ID`). Per the design decision to drop `Access_ID`
from the analytical mart, dedup at conform layer:

```sql
CREATE OR REPLACE TABLE conform_licence_broadcast AS
SELECT * EXCEPT (Access_ID, rn)
FROM (
  SELECT *,
    ROW_NUMBER() OVER (
      PARTITION BY Licence_No
      ORDER BY Access_ID DESC
    ) AS rn
  FROM stage_licence_broadcast
)
WHERE rn = 1;
```

`Access_ID` is consumed during conform but never propagated to mart.

### RRL suffix-strip (for the cross-DB Licence_No bridge, separately)

This document is about Tech_spec join; the LICENCE_NO suffix-strip is
documented elsewhere. Mentioned here only because the merged DeviceDetails
also exposes `licence_no` — that's the RRL form (with `/N`) and is not
suffix-stripped at the mart layer.

## Anchor and join shape

**Anchor**: RRL `device_details`. Every transmitter (broadcast or otherwise)
is represented as a single row in the merged `DeviceDetails` class.

**Joins**: two `LEFT JOIN`s, one to each of `.mdb Tech_spec` and
`.mdb temporary_Licence`. Use `COALESCE` to merge attributes from whichever
source the bridge resolves to.

```sql
CREATE OR REPLACE TABLE merged_device_details AS
SELECT
  -- RRL anchor fields
  d.SDD_ID                        AS sdd_id,
  d.LICENCE_NO                    AS licence_no,
  d.SITE_ID                       AS site_id,
  d.TECH_SPEC_ID                  AS tech_spec_id,
  d.FREQUENCY                     AS frequency_hz,
  d.EIRP                          AS eirp_w,
  d.EIRP_UNIT                     AS eirp_unit,
  d.HEIGHT                        AS antenna_height_m,
  d.AZIMUTH                       AS azimuth_deg,
  d.STATION_TYPE                  AS station_type,
  d.AUTHORISATION_DATE            AS authorisation_date,
  d.CALL_SIGN                     AS call_sign,
  d.CLASS_OF_STATION_CODE         AS class_of_station,
  d.POLARISATION                  AS polarisation_label,
  d.DEVICE_TYPE                   AS device_type,
  d.BANDWIDTH                     AS bandwidth_hz,

  -- Cross-source broadcast attributes (NULL for non-broadcast)
  COALESCE(ts.Mode,        tl.Mode)              AS broadcast_mode,
  COALESCE(ts.Category,    tl.Licence_Sub_Type)  AS broadcast_category,
  COALESCE(ts.Channel,     tl.Channel)           AS broadcast_channel,
  COALESCE(ts.Plan_Name,   tl.Plan_ID::TEXT)     AS broadcast_plan_name,
  COALESCE(ts.Date_Determined, tl.Start_date)    AS tech_spec_date_determined,

  -- Provenance flag — signals which source provided the broadcast attributes
  CASE
    WHEN ts.Tech_Spec_ID IS NOT NULL THEN 'permanent'
    WHEN tl.Tech_Spec_ID IS NOT NULL THEN 'temporary'
    ELSE NULL
  END                              AS broadcast_licence_kind

FROM stage_rrl_device_details d
LEFT JOIN conform_tech_spec ts
  ON ts.Tech_Spec_ID::TEXT = d.TECH_SPEC_ID
LEFT JOIN conform_temporary_licence tl
  ON tl.Tech_Spec_ID::TEXT = d.TECH_SPEC_ID;
```

## Recoverability — orphan analysis

| Orphan side | Without `temporary_Licence` | With `temporary_Licence` |
|---|---:|---:|
| RRL devices with no `.mdb` match | 175 | **51** |
| `.mdb` Tech_specs with no RRL ref | 32 | 50 (32 from `Tech_spec` + 18 from `temporary_Licence`) |

So the union join recovers **124 of 175 RRL orphans (~71%)** by including
`temporary_Licence`. Without it, those 124 devices would have NULL broadcast
attributes despite being legitimate TCBL stations.

The 51 persistent RRL orphans are **all on currently-active licences**
(`STATUS = '1'`, not expired). They represent snapshot-misalignment between
the daily-refreshed RRL and the lower-cadence broadcast `.mdb` — likely
new services that haven't been ingested into the `.mdb` yet, or recently
decommissioned services that the RRL has cleaned up but the `.mdb` still
carries.

The 50 `.mdb` orphans are similar — stale or transitional records on the
`.mdb` side without an RRL counterpart.

These ~100 records are tolerated in the merged class:
- Broadcast attributes (Mode, Category, etc.) are NULL where the bridge fails
- The RRL anchor row is preserved regardless
- An audit query at conform layer can list them for monitoring purposes

## Audit query (recommended at conform layer)

```sql
-- RRL devices with TECH_SPEC_ID populated but no .mdb match
SELECT d.SDD_ID, d.LICENCE_NO, d.TECH_SPEC_ID, d.CALL_SIGN
FROM stage_rrl_device_details d
WHERE d.TECH_SPEC_ID IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM conform_tech_spec ts WHERE ts.Tech_Spec_ID = d.TECH_SPEC_ID)
  AND NOT EXISTS (SELECT 1 FROM conform_temporary_licence tl WHERE tl.Tech_Spec_ID = d.TECH_SPEC_ID);

-- .mdb Tech_specs (incl. temporary) with no RRL device referencing them
WITH all_mdb_tech AS (
  SELECT Tech_Spec_ID FROM conform_tech_spec
  UNION
  SELECT Tech_Spec_ID FROM conform_temporary_licence
)
SELECT a.Tech_Spec_ID
FROM all_mdb_tech a
WHERE NOT EXISTS (SELECT 1 FROM stage_rrl_device_details d WHERE d.TECH_SPEC_ID = a.Tech_Spec_ID::TEXT);
```

These can be exposed as reports for data-quality monitoring without affecting
the production mart.

## Multiplicity (post-conform)

```
RRL device_details        ──(0..*)──→        .mdb Tech_spec
RRL device_details        ──(0..*)──→        .mdb temporary_Licence
   │                                          (.mdb sources mutually exclusive)
   ▼
merged_device_details   (one row per RRL device row)
```

- Each RRL device row joins to **at most one** `.mdb` source (the two `.mdb`
  tables share a Tech_Spec_ID namespace and don't overlap).
- The `broadcast_licence_kind` field disambiguates which source contributed
  the attributes for any given row.

## Decisions captured in this document

1. **Anchor**: RRL `device_details`, not `.mdb` Tech_spec. RRL is the broader
   row population and the system of record for all transmitter equipment.
2. **Two-source join**: `LEFT JOIN` to both `Tech_spec` and `temporary_Licence`.
   Recovers ~71% of would-be RRL orphans. `COALESCE` selects the populated source.
3. **Add `broadcast_licence_kind` derived field**: signals whether broadcast
   attributes came from a permanent or temporary licence record. Useful for
   CBF, since TCBLs have shorter terms and slightly different funding implications.
4. **Dedup `.mdb Tech_spec` and `.mdb Licence` at conform layer**, not at mart.
   The dedup logic uses `ROW_NUMBER()` partitioned by the natural key with
   `Date_Varied DESC` (Tech_spec) or `Access_ID DESC` (Licence) as the
   tiebreaker. `Access_ID` is consumed but not propagated.
5. **Tolerate ~100 persistent orphans**. They are snapshot-misalignment between
   the two ACMA sources, not structural failures, and can't be eliminated by
   adding more auxiliary tables. Audit queries surface them for monitoring.
6. **Don't use `TCS_ID`, `EFL_ID`, or `DROPTHROUGH_ID` in the bridge**.
   These are unrelated identifier columns despite their cross-coincidental
   value matches; they would introduce false joins.

## Open questions deferred

- Whether to retain `tech_spec_ImportErrors` for ETL telemetry. Currently
  carries only 5 rows of type-conversion logs; not analytically useful.
  Decision: drop from staging unless a future ETL needs to consume it.

## What this document does not cover

- The Licence-side cross-DB join (`RRL licence` ↔ `.mdb Licence` via
  suffix-stripped `licence_no_root`). That bridge is independent of the
  Tech_spec bridge and is documented in the master design.
- The Site join (RRL `site` is the canonical source; `.mdb`'s denormalised
  Lat/Long fields aren't an alternative source).
- The Client join (RRL `client` is canonical; `.mdb`'s denormalised
  organisation fields aren't an alternative source).

## References

- `cbf_master_db_design.md` — overall master DB design and decisions
- `listening_range_estimate.txt` — fields preserved for range estimation
- `acma_master_db_v1.0.0.uxf` — current reference UML diagram
