CREATE SCHEMA IF NOT EXISTS conform;

CREATE OR REPLACE TABLE conform.dim_site AS
SELECT site_id, latitude, longitude, elevation, ST_Point(longitude, latitude) AS geom
FROM staging.acma_spectra_site;
