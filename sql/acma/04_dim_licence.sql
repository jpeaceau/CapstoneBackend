-- 2. Create dim_licence
CREATE SCHEMA IF NOT EXISTS conform;

-- We use Spectra licence as the anchor, and LEFT JOIN the Broadcast Licence 
-- (stripping the /X suffix) to recover the category and call signs.

CREATE OR REPLACE TABLE conform.dim_licence AS
SELECT 
    -- Standardise to 'base/index' format
    SPLIT_PART(CAST(L.LICENCE_NO AS VARCHAR), '/', 1) || '/' || 
        COALESCE(NULLIF(SPLIT_PART(CAST(L.LICENCE_NO AS VARCHAR), '/', 2), ''), '1') AS licence_no,
    SPLIT_PART(CAST(L.LICENCE_NO AS VARCHAR), '/', 1) AS base_licence_no,
    COALESCE(TRY_CAST(SPLIT_PART(CAST(L.LICENCE_NO AS VARCHAR), '/', 2) AS INTEGER), 1) AS sublicense_index,
    CAST(L.CLIENT_NO AS BIGINT) AS client_no,
    
    COALESCE(BL.Licence_Type, 'UNKNOWN') AS licence_category_name,
    COALESCE(BL.Licence_Sub_Type, 'UNKNOWN') AS licence_type_name,
    
    LS.STATUS_TEXT AS status,
    CAST(L.DATE_ISSUED AS DATE) AS date_issued,
    CAST(L.DATE_OF_EFFECT AS DATE) AS date_of_effect,
    CAST(L.DATE_OF_EXPIRY AS DATE) AS date_of_expiry,
    true AS is_active,
    
    -- If it exists in the broadcast table, it is a broadcasting licence
    CASE WHEN BL.Licence_No IS NOT NULL THEN true ELSE false END AS is_broadcasting,
    
    BL.Callsign AS call_sign,
    B.ON_AIR_ID AS on_air_id,
    B.REGION_CATEGORY AS region_category,
    B.COMMUNITY_INTEREST AS community_interest

FROM staging.acma_spectra_licence L
LEFT JOIN staging.acma_spectra_licence_status LS 
    ON L.STATUS = LS.STATUS
LEFT JOIN staging.acma_spectra_bsl B
    ON CAST(L.BSL_NO AS VARCHAR) = CAST(B.BSL_NO AS VARCHAR)
-- Deduplicate Broadcast Licence to avoid multiplying rows
LEFT JOIN (
    SELECT 
        Licence_No,
        MAX(Licence_Type) as Licence_Type,
        MAX(Licence_Sub_Type) as Licence_Sub_Type,
        MAX(Callsign) as Callsign
    FROM staging.acma_broadcast_licence
    GROUP BY Licence_No
) BL 
    ON SPLIT_PART(CAST(L.LICENCE_NO AS VARCHAR), '/', 1) = CAST(BL.Licence_No AS VARCHAR);
