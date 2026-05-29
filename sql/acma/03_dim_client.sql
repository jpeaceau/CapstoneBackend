-- 1. Create dim_client
CREATE SCHEMA IF NOT EXISTS conform;

CREATE OR REPLACE TABLE conform.dim_client AS
SELECT 
    CAST(C.CLIENT_NO AS BIGINT) AS client_no,
    CT.NAME AS client_type,
    FS.FEE_STATUS_TEXT AS client_fee_status,
    IC.DESCRIPTION AS industry_category,
    C.LICENCEE AS licencee,
    C.TRADING_NAME AS trading_name,
    C.ACN AS acn,
    C.ABN AS abn,
    C.POSTAL_SUBURB AS postal_suburb,
    CAST(C.POSTAL_POSTCODE AS TEXT) AS postal_postcode
FROM staging.acma_spectra_client C
LEFT JOIN staging.acma_spectra_client_type CT ON C.CLIENT_TYPE_ID = CT.TYPE_ID
LEFT JOIN staging.acma_spectra_fee_status FS ON C.FEE_STATUS_ID = FS.FEE_STATUS_ID
LEFT JOIN staging.acma_spectra_industry_cat IC ON C.CAT_ID = IC.CAT_ID;
