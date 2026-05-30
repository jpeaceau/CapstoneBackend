-- Create ClientBSLFlags extension table as per ADR-0008

CREATE OR REPLACE TABLE conform.client_bsl_flags AS
SELECT
    l.client_no,
    
    -- License Category Flags (from Broadcast DB)
    CAST(MAX(CASE 
        WHEN bl.Licence_Sub_Type LIKE '%Community%' OR bl.ABA_Purpose = 'Community' 
        THEN 1 ELSE 0 END) AS BOOLEAN) AS is_community,
    CAST(MAX(CASE 
        WHEN bl.Licence_Sub_Type LIKE '%Commercial%' OR bl.ABA_Purpose = 'Commercial' 
        THEN 1 ELSE 0 END) AS BOOLEAN) AS is_commercial,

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
LEFT JOIN staging.acma_broadcast_licence bl 
    ON SPLIT_PART(CAST(l.LICENCE_NO AS VARCHAR), '/', 1) = CAST(bl.Licence_No AS VARCHAR)
WHERE l.BSL_NO NOT LIKE '%and%' 
GROUP BY l.client_no;
