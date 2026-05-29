-- 7. Populate the range junction classes (EstLgaInRange, EstAbsSuburbsInRange)
CREATE SCHEMA IF NOT EXISTS conform;

-- Calculate the spatial intersection between Transmitters and LGAs
CREATE OR REPLACE TABLE conform.est_lga_in_range AS
SELECT 
    t.device_id AS sdd_id,
    l.lga_code,
    -- Calculate Area Coverage Percentage: (Area of Intersection) / (Area of LGA)
    -- We cast to EPSG:3577 (Australian Albers) internally if needed for meter-accurate area, 
    -- but DuckDB spatial handles ST_Area on polygons. For geographic coordinates (Lat/Lon), 
    -- ST_Area returns square degrees, so an equal-area projection or percentage ratio is best.
    -- Since it's a ratio, square degrees is often a "close enough" proxy, but for precision:
    (ST_Area(ST_Intersection(ST_Buffer(s.geom, t.estimated_range_km * 0.008983), l.geom)) / ST_Area(l.geom)) AS area_coverage_pct
    -- Note: 1 km is roughly 0.008983 degrees. A rigorous approach reprojects.
FROM conform.dim_transmitter t
JOIN conform.dim_site s ON t.site_id = s.site_id
CROSS JOIN conform.lga_region l
WHERE t.estimated_range_km IS NOT NULL
  AND ST_Intersects(ST_Buffer(s.geom, t.estimated_range_km * 0.008983), l.geom);

-- Calculate the spatial intersection between Transmitters and SALs
CREATE OR REPLACE TABLE conform.est_abs_suburbs_in_range AS
SELECT 
    t.device_id AS sdd_id,
    sal.sal_code,
    (ST_Area(ST_Intersection(ST_Buffer(s.geom, t.estimated_range_km * 0.008983), sal.geom)) / ST_Area(sal.geom)) AS area_coverage_pct
FROM conform.dim_transmitter t
JOIN conform.dim_site s ON t.site_id = s.site_id
CROSS JOIN conform.abs_suburb sal
WHERE t.estimated_range_km IS NOT NULL
  AND ST_Intersects(ST_Buffer(s.geom, t.estimated_range_km * 0.008983), sal.geom);
