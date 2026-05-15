-- description: ABS SAL gazetteer dimension. Populated from ASGS SAL boundary file.

CREATE TABLE IF NOT EXISTS abs_suburb (
  sal_code          TEXT PRIMARY KEY,
  sal_name          TEXT NOT NULL,
  state             TEXT,
  total_population  INTEGER,
  area_sqkm         DECIMAL(10, 2),
  is_remainder      BOOLEAN NOT NULL DEFAULT FALSE,
  asgs_edition      TEXT
);

-- Sentinel row for sites whose lat/lon cannot be resolved (offshore, Antarctic, etc.)
-- See ADR-0006.
INSERT OR IGNORE INTO abs_suburb (sal_code, sal_name, state, total_population, area_sqkm, is_remainder, asgs_edition)
VALUES ('UNDEFINED', 'Undefined', NULL, 0, 0, FALSE, NULL);
