# CBF Master Database — Findings, Decisions & Extended Plan

This document captures the design state of the Community Broadcasting Foundation
(CBF) master database project as of 2026-05-08, drawn from analysis of the ACMA
RRL (Spectra) public extract, the ACMA broadcast `.mdb` extract, the `Summary
of Spectra RRL Format.xlsx` data dictionary, and `RRLDataDownloads_ERD.jpg`.

## Purpose

A daily-refreshed analytical database, populated from public ACMA data,
enriched with ABS demographic geography and ACNC charity-register information,
serving (a) CBF's analytical dashboards (Power BI), and (b) a CLI validation
tool that cross-checks applicant declarations against external sources.

## Sources

### ACMA RRL (Spectra)

- 24 CSV extracts, ~700 MB compressed, refreshed daily.
- DDL in `cr_tables_oracle.sql`. Note: this DDL declares no constraints — no PK,
  FK, NOT NULL, or UNIQUE. All such constraints have been derived empirically.
- Scope: every radiocommunications licence in Australia (apparatus + service),
  ~163,698 licence records, ~2.1 M device records, ~14,484 clients.

### ACMA broadcast `.mdb` (BroadcastTransmitterAccess.mdb)

- 14 tables. Coverage limited to current-active broadcast transmitters
  (~5,940 `Tech_spec` rows, ~5,932 `Licence` rows, ~144 `temporary_Licence`).
- Carries the broadcast-specific operational data (radiation patterns, mast
  configurations, tech-specs) that is absent or thin in the RRL.

### ABS (Australian Bureau of Statistics)

- Free spatial layers (SAL, Mesh Block, SA1) under the ASGS standard.
- Demographic data (Census, ERP, SEIFA) attached to SA1 / Mesh Block, **not**
  to SAL directly. SAL is a gazetteer (geometry + name only).
- Refresh cadence: ~5-yearly for boundaries; annual for ERP.

### ACNC (Australian Charities and Not-for-profits Commission)

- Free public Charity Register CSV, refreshed monthly, joined on ABN.
- Provides charity subtype, beneficiary categories, activities, DGR status,
  charity size. Distinct from BSA's NFP requirement (see below).
- Annual Information Statement (AIS) dataset: financials, volunteer/staff
  counts. Annual cadence.

## Key empirical findings

### Structural / schema

- `device_details.SDD_ID` is the natural PK — 100 % unique, 0 nulls across
  2,114,653 rows.
- `device_details.EFL_ID` and `DEVICE_REGISTRATION_IDENTIFIER` are nullable
  unique alternate keys (not PK candidates due to nullability), aligning to
  legacy identifier registers.
- `RELATED_EFL_ID` is a self-referential FK back into `device_details.EFL_ID`
  (resolves on ~49 % of populated values; the rest are stale references to
  decommissioned paired devices).
- `LICENSING_AREA` is misnamed: it's a 5-row density-category dictionary
  (1=Australia, 2=High Density, 3=Medium Density, 4=Low Density, 5=Remote
  Density), not a geographic region register. The `DESCRIPTION` column is the
  human-readable label.
- `ANTENNA_PATTERN` has no clean PK. Composite `(ANTENNA_ID, AZ_TYPE, ANGLE)`
  is the natural key but contains 569 known duplicates (re-measurements with
  conflicting `ATTENUATION` values). `ANGLE_REF` is a dead column (always 0).
- `LICENCE_HRP` appears in the published ERD but not in `cr_tables_oracle.sql`
  or as a CSV in this distribution — flagged as `<<external>>` in the UML.

### Cross-database joins

- `Mast.Device_ID = Tech_spec.Device_ID` joins at 100 % (299/299 distinct).
  The `.mdb`'s declared `Mast → Licence` relationship via `Device_ID` is
  misleading — those are different number spaces (small-int vs big-int). The
  real path is `Mast → Tech_spec → Licence` via `Tech_Spec_ID`.
- `Tech_spec.Tech_Spec_ID = device_details.TECH_SPEC_ID` joins at ~99.25 %
  (broadcast subset). This is the cleanest cross-database bridge.
- `broadcast Licence.Licence_No = RRL licence.LICENCE_NO` joins at ~99.07 %
  after stripping the `/N` suffix from the RRL side.
- `FORMER_DEVICE_IDENTIFIER` is structurally redundant for joining — every
  FDI-bearing row already has a non-null `LICENCE_NO` and `SDD_ID`. Treat as
  audit-trail metadata, not a join key.

### FK validations performed

- `device_details.POLARISATION → antenna_polarity.POLARISATION_CODE`: 100 %
  match across 2,098,015 non-null rows; all 12 dictionary codes are used.
- `access_area.AREA_CATEGORY → licensing_area.LICENSING_AREA_ID`: 100 %
  match across all 28 access-area rows.
- `applic_text_block.APTB_ITEM → reports_text_block.RTB_ITEM`: 99.95 % at
  row level, with a duplicate-key issue in `reports_text_block` requiring
  composite `(RTB_ITEM, RTB_CATEGORY)` resolution.
- `auth_spectrum_area` and `auth_spectrum_freq` share composite PK
  `(LICENCE_NO, AREA_CODE)`. Header-detail relation: 100 % bidirectional
  coverage; 36 areas have two frequency-range rows.
- Numerous nullable FKs validated against expected sparse-population
  patterns (e.g., `device_details.SA_ID` 100 % null except for satellite
  earth stations, `BSL_NO` 96.4 % null except for broadcasters).

### Operational / activity signals

- ACMA does not publish broadcast logs, listener data, or operational status.
  The data records the **right to broadcast**, not the **act of broadcasting**.
- `HOURS_OF_OPERATION` is too sparsely populated to use for inference. Only
  3 distinct values across 2.1 M rows (96.6 % blank, 3.4 % `00:00-23:59`,
  one `18:00-07:00`). Two interpretations across dictionaries (AM Day/Night
  switching vs generic operating hours) — both lead to the field being
  unusable for inferring active vs silent.
- Best practical "active broadcasting" proxy:
  ```
  WHERE licence.STATUS = '1'                        -- Granted
    AND DATE_OF_EXPIRY > CURRENT_DATE
    AND device_details.STATION_TYPE IN (NULL, '', 'Main')
  ```
- `site.SITE_PRECISION`: 63.6 % within 10 m, 12 % within 100 m, 24.4 %
  Unknown. Buffer-based spatial joins should filter or inflate buffers for
  Unknown-precision rows.

### Community broadcaster filter

- `licence.LICENCE_CATEGORY_NAME = 'Community Broadcasting'` yields 821
  licences across 309 distinct licensees.
- Cross-reference: `broadcast Licence.ABA_Purpose = 'Community'` (474) and
  `bsl.MEDIUM_CATEGORY × COMMUNITY_INTEREST` populate the same universe via
  different paths.
- Remote Indigenous Broadcasting Service (RIBS) is not a separate licence
  type — it's a subset of Community Broadcasting where
  `bsl.COMMUNITY_INTEREST IN ('Indigenous', 'Torres Strait Islanders')` AND
  `bsl.REGION_CATEGORY = 'Remote'` (~141 BSLs).
- Temporary Community Broadcasting Licences (TCBL) live in the broadcast
  `.mdb` `temporary_Licence` table (~144 rows).

### Identifier coverage on community broadcasters

- 98.7 % of community broadcasting licensees have either an ABN or ACN
  populated.
  - 87.7 % ABN only (state-incorporated associations)
  - 10.7 % ABN + ACN (ASIC-registered companies, mostly CLG)
  - 0.3 % ACN only (rare; investigate)
  - 1.3 % neither (4 anomalies: Lower Clarence Community Radio, Norfolk
    Island Radio, Yungngora Community Council, Indulkana Community Council;
    all hold active multi-year licences — data-capture gaps, not
    eligibility issues).
- Implies a strong validator check: missing ABN+ACN for community broadcasting
  licensees is almost always a data-quality gap to flag for follow-up, not
  evidence of ineligibility.

## Eligibility framework (BSA section 84)

- Community broadcasting licensees must be a **company limited by guarantee**
  (or, in ACMA's accepted practice, a state-incorporated association — same
  structural NFP guarantees).
- Partnerships are not eligible: not a company, no structural NFP guarantee,
  not interchangeable with ACNC registration.
- ACNC registration is **not required** by the BSA — it tests purpose, not
  corporate structure. Many genuinely NFP community broadcasters are not
  ACNC-registered. ABR `EntityType` is the corporate-form gate; ACNC is
  enrichment.
- Eligible corporate forms (post-validation):
  - Company limited by guarantee (CLG) — has ABN + ACN
  - State-incorporated association — has ABN, no ACN
  - Local government / public body — special category
  - **Not** Pty Ltd, Public Co (for-profit), Partnership, Trust (without CLG
    trustee), or unincorporated association.

## Master database design

### Layered architecture

```
staging  ← raw 1:1 reflections of source CSVs, typed and deduplicated
   │
conform  ← cross-DB joins, suffix-stripped LICENCE_NO bridge, deduplications,
   │       community-broadcaster filter applied
   │
mart     ← dimensional tables for analytics + bridge tables for spatial reach
```

### Mart tables (planned)

```
dim_site
  - site_id, lat, lon, site_precision, elevation_m, hcis_l2, postcode, state, ...
  
dim_transmitter
  - device_id (= SDD_ID), site_id, antenna_id, eirp_w, frequency_hz,
    antenna_height_m, azimuth_deg, tilt_deg, polarisation_code,
    class_of_station_code, ...
  - estimated_range_km          (rule-of-thumb)
  - estimated_range_band        (Small/Medium/Large/Major)

dim_licensee
  - client_no, licencee_name_acma, trading_name_acma, abn, acn,
    postal_street, postal_suburb, postal_state, postal_postcode,
    postal_sal_code, is_po_box_address, industry_cat_id, client_type_id,
    fee_status_id
  - abr_entity_name, abr_entity_type, abr_status, abr_office_state,
    abr_office_postcode, abr_office_suburb, abr_office_sal_code     [v2]
  - acnc_registered, acnc_status, acnc_charity_size, acnc_dgr_endorsed,
    acnc_subtype                                                     [v2]

dim_licence
  - licence_no (rrl, with /N suffix), licence_no_root (suffix-stripped),
    client_no, sv_id, ss_id, status, status_text,
    licence_type_name, licence_category_name,
    date_issued, date_of_effect, date_of_expiry,
    bsl_no, ap_id, awl_type
  - is_community_broadcasting, is_temporary_community, is_ribs

dim_bsl
  - bsl_no, medium_category, region_category, community_interest,
    bsl_state, date_commenced, on_air_id, call_sign, area_code
  - Joins to bsl_area for area_name

dim_abs_sal
  - sal_code, sal_name, state, total_population, is_remainder

dim_abs_meshblock
  - mb_code, sal_code, sa1_code, sa2_code, lga_code, population_erp
  - geom (in PostGIS / GeoPackage sibling)

bridge_site_reach_suburb
  - site_id, sal_code, total_population, covered_population,
    pop_coverage_pct, reach_band, effective_audience
  - PK (site_id, sal_code), threshold ≥ 20 %

vw_site_host_suburb        - 1:1, SAL containing the site lat/lon
vw_sector_reach_suburb     - max-attribution rollup across stations
vw_community_broadcasters  - filtered subset for CBF analyses
vw_validator_summary       - source-of-truth for the CLI tool
```

### Filtering policy

- **Filter at view level, not at staging.** Retain all licence types in
  staging/conform; views express the community-broadcasting subset.
- This supports contextual statistics like "% of community broadcasters at
  this site" which require unfiltered data underneath.

### Refresh strategy

- **Daily full reload at 04:00 AEST.**
- ACMA bulk ZIP downloaded each morning; conditional `If-Modified-Since`
  to skip when ACMA hasn't republished.
- Atomic-swap pattern: load into shadow tables, validate, rename in a
  single transaction. Dashboards continue serving previous day's data on
  failure.
- 30-day retention of source ZIPs for rollback / audit.
- ACNC monthly bulk filtered to known ABNs (~11,000 from `dim_licensee`).
- ABS spatial layers loaded once per ASGS edition (~5-yearly cadence).

### Operational requirements

- Failure alerting (email or webhook) on:
  - download failure / file < 100 MB sanity threshold
  - row-count drop > 20 % vs prior day
  - FK orphans in conform layer
  - job failure to complete by 05:00
- Retry with backoff: 3 attempts at 10/30/90 min spacing.
- Idempotent reruns: truncate-and-reload throughout, no append steps.

## Listening-range estimate

Conservative rule-of-thumb formula for tooltip display:

```
estimated_range_km =
  CASE
    WHEN Mode = 'FM Radio'
      THEN 13 × (eirp_kw)^0.4 × √(antenna_height_m / 100)
    WHEN Mode IN ('Digital Radio', 'Digital TV') AND frequency_hz < 300e6   -- DAB+/DTV-VHF
      THEN 11 × (eirp_kw)^0.4 × √(antenna_height_m / 100)
    WHEN Mode = 'Digital TV' AND frequency_hz >= 300e6   -- DTV-UHF
      THEN  9 × (eirp_kw)^0.4 × √(antenna_height_m / 100)
    ELSE NULL                                    -- AM excluded
  END
```

- Accuracy: ±30 % on flat terrain, worse in hilly areas.
- AM medium-wave excluded (ground-wave + skywave physics differ).
- Display banded: Small (<15 km) / Medium (15–40) / Large (40–80) / Major (>80).
- Field-preservation list documented in `listening_range_estimate.txt`.
- Future upgrade: replace with ACMA spatial coverage layers OR run SPLAT! /
  GRASS r.coverage against Geoscience Australia 1-second DEM, replacing the
  scalar with polygon coverage rendered via Power BI ArcGIS Maps.

## ABS spatial integration

### Layer choice

- **SAL (Suburbs and Localities)** for naming — customer-facing labels.
- **Mesh Block (MB)** for population — ABS publishes ERP at MB grain.
- **MB ↔ SAL concordance** (free from ABS) connects the two.
- SA1 / SA2 layers for richer demographic enrichment in v2.

### Spatial-join methodology

- Per station: compute conservative buffer = circle around (lat, lon) with
  radius `estimated_range_km × 0.7` (conservative downward bias).
- For each Mesh Block intersecting the buffer:
  - `mb_overlap_fraction = ST_Area(ST_Intersection(buffer, mb.geom)) / ST_Area(mb.geom)`
  - `mb_pop_in_buffer = mb.population_erp × mb_overlap_fraction`
- Roll Mesh Blocks up to SAL via concordance.
- Compute `pop_coverage_pct = covered_population / total_population` per
  (site, SAL).
- Filter to `pop_coverage_pct ≥ 20 %` at load (10 % floor for view-level
  flexibility).
- Bands: Primary (≥ 80 %) / Substantial (50–80 %) / Partial (20–50 %).
- Effective audience: `total_pop × coverage_pct × band_factor`
  (Primary 1.0 / Substantial 0.7 / Partial 0.4).

### Coordinate-system care

- Reproject to a metric CRS (GDA2020 / EPSG:7855–7857 MGA zones, or
  EPSG:3577 GDA94 Australian Albers) before computing distance buffers.
- Store ABS data in current ASGS edition (2021 until 2026 release).

### Implementation

- GeoPackage + GeoPandas for spatial work; final bridge tables stored as
  plain SQL in master DB.
- PostGIS optional alternative if spatial queries become a runtime concern.
- Spatial join runs once per ETL cycle (4am window).

### "No overlap" semantics

- Within a station: bands are mutually exclusive by construction.
- Between stations: separate `vw_sector_reach_suburb` derives max-attribution
  rollup (each suburb counted once at its best coverage); raw bridge
  preserves per-station detail for individual analyses.
- Between host-vs-reach views: dashboarding discipline keeps them distinct.

## ABR / ACNC integration

### ABR (deferred)

- Bulk Extract from ABR (free, ~10–15 GB monthly XML).
- 76.5 % of `client` rows have ABN/ACN populated (98.7 % among community
  broadcasters specifically).
- Adds: `EntityName`, `EntityType`, `MainBusinessAddress`, `ABNStatus`.
- Primarily useful for NFP-eligibility verification via `EntityType`
  (CLG / Inc. Assn / Trust / Pty Ltd flag).
- Lower priority since RRL `client.POSTAL_*` already supplies the
  "office suburb" charting requirement at 100 % coverage.

### ACNC (planned)

- Free Charity Register CSV, ~50 MB monthly.
- Joined on ABN; expect ~60–80 % match rate for community broadcasters.
- Adds: subtypes (Religion / Education / etc.), beneficiary categories,
  activities, DGR status, charity size.
- ACNC is **enrichment**, not a structural-eligibility gate.
- Useful for cross-validation against ACMA `bsl.COMMUNITY_INTEREST` —
  e.g., a station declaring "Religious - Christian" should ACNC-register
  with subtype "Advancing religion" + activity "Religious activities".

## Validation system (CLI tool)

### Purpose

Three-way cross-check of CBF applicant declarations against ACMA and ACNC.
Framed as **supportive, not punitive**: surface discrepancies for follow-up,
not eligibility rejection.

### Validation matrix

| CBF declaration | ACMA-side check | ACNC-side check | Confidence |
|---|---|---|---|
| Christian | `bsl.COMMUNITY_INTEREST` contains "Christian" | charity has *Advancing religion* + name keyword match | strong (3-way) |
| Muslim | `bsl.COMMUNITY_INTEREST` contains "Islamic" | charity has *Advancing religion* + name keyword match | strong (3-way) |
| Non-Muslim Religious | `bsl.COMMUNITY_INTEREST` is "Religious - *" not Christian/Islamic | *Advancing religion* without Muslim keywords | partial (3-way fuzzy) |
| Metro | `bsl.REGION_CATEGORY = 'Metropolitan'` | (no equivalent) | strong (2-way) |
| Suburban | (no clean ACMA equivalent — verify mapping with CBF) | (no equivalent) | inconclusive |
| Regional | `bsl.REGION_CATEGORY = 'Regional'` | (no equivalent) | strong (2-way) |
| Remote | `bsl.REGION_CATEGORY = 'Remote'` | (no equivalent) | strong (2-way) |

### Eligibility checks

- Licence held: must include at least one of:
  - `LICENCE_CATEGORY_NAME = 'Community Broadcasting'` (CBL/RIBS)
  - Entry in broadcast `.mdb` `temporary_Licence` (TCBL)
- Verdicts: ✓ Eligible / ⚠ Mixed / ✗ Ineligible (with detail).
- Per-licence resolution; report all licences held by the licensee for
  context.
- Currency: filter to `STATUS = 'Granted'` AND not expired.

### Identification check

- Flag community broadcasters missing both ABN and ACN (the 1.3 % anomaly
  pattern). Frame as data-capture gap, not ineligibility.
- Flag for-profit `EntityType` (Pty Ltd, Public Co, Partnership) holding a
  community licence — substance test, recommend human review.

### Output

- Terminal table per applicant with checks/crosses/inconclusives.
- Sector context: per-site community-broadcaster mix, suburb reach,
  uniqueness flags.
- Summary block with top divergences and confidence-weighted verdicts.
- `--format json|csv|html` for downstream automation.

### Architecture

- CLI reads from the **same master DB** that powers Power BI dashboards.
- Reference data cached locally as SQLite/DuckDB; refreshed via
  `cbf-validate refresh-{acma,acnc}` subcommands.
- Confidence scoring: 3-of-3 = high; 2-of-2 (third N/A) = high;
  2-of-3 differ = medium-low; keyword-based = medium.

## Site-level context metrics

Beyond the validator's per-applicant verdicts, the master DB will publish
site-context aggregates:

- `total_broadcasters_at_site` / `community_broadcasters_at_site`
  (using active-licence proxy, not raw licence count).
- `community_share_at_site_pct` (informational, with documented caveats).
- `is_community_only_site` (boolean — small dedicated towers).
- `broadcaster_mix_at_site` (text — "3 commercial, 2 community, 1 LPON").
- `reaching_station_count` per suburb (from `vw_sector_reach_suburb`).
- `unique_community_interest_tags_per_suburb` (diversity index).

## Outstanding decisions / next steps

### Immediate

- **Decide what data to keep** from the two ACMA databases (RRL + broadcast
  `.mdb`). Drop dead columns flagged as `<<dead>>` (e.g., `Tech_spec.Sub_Category`,
  `Tech_spec.Zone/Easting/Northing`, `Radiation_pattern.Elevation`,
  `ANTENNA_PATTERN.ANGLE_REF`). Retain everything else for use in either
  the analytical mart or the validator.
- **Test the joins** recorded in `acma_master_db_v1.0.0.uxf` empirically
  against the data, confirming that each FK relation actually resolves at
  the rate the diagram implies. Specifically:
  - All cross-DB green-line `Tech_Spec_ID` joins
  - All yellow-line `LICENCE_NO` joins (with suffix-strip)
  - All blue-line `BSL_No` joins
  - Other declared FK relations
- Cross-check `LICENCE_HRP` existence — is it actually published in the
  current RRL distribution, or is it ERD-only?

### Pending UMLetino edits (geometric, manual)

- Add `User_speccond_tech_spec` as 4th child of `NotesClass`.
- Draw `AUTH_SPECTRUM_FREQ ↔ AUTH_SPECTRUM_AREA` composite-key relation.
- Annotate broadcast↔RRL `Licence_No` yellow line with suffix-strip note.
- Resolve the `Licence.Device_ID / Access_ID {FK}` semantic question (drop
  marker or annotate as legacy).

### Deferred / future enhancements

- ABR Bulk Extract integration (Path A, monthly cadence).
- ACNC charity-register integration (Path A, monthly + on-demand API for
  newly-discovered ABNs).
- CBAA member-directory enrichment (`is_active_per_cbaa` flag).
- ACMA spatial coverage-layer integration (replaces rule-of-thumb range
  with surveyed contour polygons).
- G-NAF address geocoding for accurate suburb resolution of licensee
  postal addresses.
- SPLAT! / GRASS r.coverage propagation modelling against terrain DEM.
- Stream-URL liveness probing for "currently airing" confidence.
- Historical snapshots: `fact_licence_snapshot` daily-grain immutable
  fact table for time-series analysis.
- Power BI self-service portal allowing applicants to pre-check their
  declarations against the validator before submission.

## Documentation index

Files in `/home/hotprotato/Downloads/spectra_rrl/DOC/`:

- `cr_tables_oracle.sql` — original ACMA-published DDL (no constraints).
- `Summary_of_Spectra_RRL_Format.xlsx` — ACMA data dictionary.
- `RRLDataDownloads_ERD.jpg` — ACMA-published ERD (validated against; some
  inaccuracies confirmed empirically).
- `acma_master_db_v0.0.1.uxf` — initial reference UML (broadcast `.mdb` only).
- `acma_master_db_v1.0.0.uxf` — current reference UML (both ACMA databases,
  cross-DB relations drawn, partial fixes applied).
- `check_fk_nulls.py` — script that audits FK column nullability across the
  RRL.
- `listening_range_estimate.txt` — fields preserved for the listening-range
  estimate, with notes on rule-of-thumb formula and future upgrade path.
- `cbf_master_db_design.md` — this document.

## Conventions

- Dates: ACMA uses `YYYY-MM-DD` text format throughout. Master DB stores as
  `DATE` type.
- LICENCE_NO: stripped of `/N` issue-suffix when bridging to broadcast `.mdb`.
- Coordinates: GDA2020 datum where possible; reprojected to MGA zones or
  Australian Albers for distance computations.
- Identifiers: surrogate PKs preferred where the source PK is large or
  composite (e.g., `bridge_site_reach_suburb` may have a synthetic
  `pk_id` rather than `(site_id, sal_code)` for query performance).
- Stereotypes in UML: `<<external>>` for non-shipped tables;
  `<<dead>>` for 100 %-null columns; `<<ONN>>` for empirical-only NOT NULL.
