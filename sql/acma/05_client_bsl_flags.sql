-- Create ClientBSLFlags extension table as per ADR-0008

CREATE OR REPLACE TABLE conform.client_bsl_flags AS
SELECT
    l.client_no,
    
    -- Religion Flags
    CAST(MAX(CASE WHEN b.COMMUNITY_INTEREST LIKE '%Christian%' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_christian,
    CAST(MAX(CASE WHEN b.COMMUNITY_INTEREST LIKE '%Muslim%' OR b.COMMUNITY_INTEREST LIKE '%Islamic%' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_muslim,
    
    -- Geographic Coverage Flags
    CAST(MAX(CASE WHEN b.REGION_CATEGORY = 'Metropolitan' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_metro,
    CAST(MAX(CASE WHEN b.REGION_CATEGORY = 'Suburban' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_suburban,
    CAST(MAX(CASE WHEN b.REGION_CATEGORY = 'Regional' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_regional,
    CAST(MAX(CASE WHEN b.REGION_CATEGORY = 'Remote' THEN 1 ELSE 0 END) AS BOOLEAN) AS is_remote

FROM staging.acma_spectra_licence l
JOIN staging.acma_spectra_bsl b ON CAST(l.BSL_NO AS VARCHAR) = CAST(b.BSL_NO AS VARCHAR)
WHERE l.BSL_NO NOT LIKE '%and%' -- Exclude dirty strings temporarily, assuming they are rare exceptions
GROUP BY l.client_no;
