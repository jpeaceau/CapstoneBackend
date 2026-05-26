CREATE SCHEMA IF NOT EXISTS conform;

CREATE OR REPLACE TABLE conform.dim_transmitter AS
SELECT
    sdd_id AS device_id,
    site_id,
    frequency,
    eirp AS eirp_w,
    height AS height_m,
    CASE
        WHEN frequency BETWEEN 87.5e6 AND 108e6 THEN 13 * pow(eirp / 1000.0, 0.4) * sqrt(height / 100.0)
        WHEN frequency BETWEEN 174e6 AND 230e6 THEN 11 * pow(eirp / 1000.0, 0.4) * sqrt(height / 100.0)
        WHEN frequency BETWEEN 526e6 AND 820e6 THEN 9 * pow(eirp / 1000.0, 0.4) * sqrt(height / 100.0)
        ELSE NULL
    END AS estimated_range_km
FROM staging.acma_spectra_device_details;
