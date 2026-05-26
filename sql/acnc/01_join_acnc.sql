CREATE SCHEMA IF NOT EXISTS conform;

CREATE OR REPLACE TABLE conform.dim_client AS
SELECT c.*, a.abn_status 
FROM staging.acma_spectra_client c
LEFT JOIN staging.acnc_raw a ON c.abn = a.abn;
