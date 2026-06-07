CREATE SCHEMA IF NOT EXISTS conform;

-- Note: Following the device_techSpec_join_strategy.md
-- We use the Spectra device_details as the anchor, and LEFT JOIN the broadcast Tech_spec 
-- to recover the true FM/AM frequency and EIRP for community broadcasters.

CREATE OR REPLACE TABLE conform.dim_transmitter AS
SELECT
    d.sdd_id AS device_id,
    d.site_id,
    CAST(sl.client_no AS BIGINT) AS client_no,
    -- Join with Licence table using standardized 'base/index' format
    SPLIT_PART(COALESCE(CAST(sl.LICENCE_NO AS VARCHAR), CAST(d.licence_no AS VARCHAR)), '/', 1) || '/' || 
        COALESCE(NULLIF(SPLIT_PART(COALESCE(CAST(sl.LICENCE_NO AS VARCHAR), CAST(d.licence_no AS VARCHAR)), '/', 2), ''), '1') AS licence_no,
    SPLIT_PART(COALESCE(CAST(sl.LICENCE_NO AS VARCHAR), CAST(d.licence_no AS VARCHAR)), '/', 1) AS base_licence_no,
    COALESCE(TRY_CAST(SPLIT_PART(COALESCE(CAST(sl.LICENCE_NO AS VARCHAR), CAST(d.licence_no AS VARCHAR)), '/', 2) AS INTEGER), 1) AS sublicense_index,
    
    -- Prefer Broadcast specs if available, fallback to Spectra
    CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, CAST(d.frequency AS BIGINT)) AS BIGINT) AS frequency,
    
    -- Frequency Type Classification
    CASE
        WHEN ts.Mode IS NOT NULL THEN
            CASE 
                WHEN ts.Mode = 'AM Radio' THEN 'AM'
                WHEN ts.Mode = 'FM Radio' THEN 'FM'
                WHEN ts.Mode = 'Digital Radio' THEN 'DAB+'
                WHEN ts.Mode = 'Digital TV' THEN 
                    CASE 
                        WHEN CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, CAST(d.frequency AS BIGINT)) AS BIGINT) < 300000000 THEN 'DTV-VHF'
                        ELSE 'DTV-UHF'
                    END
                ELSE ts.Mode
            END
        WHEN d.CLASS_OF_STATION_CODE IN ('BC', 'BT') THEN
            CASE
                WHEN d.CLASS_OF_STATION_CODE = 'BT' THEN 'DTV'
                WHEN CAST(d.frequency AS BIGINT) < 3000000 THEN 'AM'
                ELSE 'FM'
            END
        ELSE 'Other'
    END AS frequency_type,
    
    CAST(COALESCE(ts.Max_ERP, CAST(d.eirp AS DOUBLE)) AS DOUBLE) AS eirp_w,
    CAST(TRY_CAST(d.height AS DOUBLE) AS DOUBLE) AS height_m,
    
    -- Rule-of-thumb estimated range
    CASE
        WHEN ts.Mode = 'FM Radio' THEN 
            13 * pow(CAST(COALESCE(ts.Max_ERP, CAST(d.eirp AS DOUBLE)) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN TRY_CAST(d.height AS DOUBLE) > 0 THEN TRY_CAST(d.height AS DOUBLE) ELSE 0 END / 100.0)
        WHEN ts.Mode IN ('Digital Radio', 'Digital TV') AND CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, CAST(d.frequency AS BIGINT)) AS BIGINT) < 300000000 THEN 
            11 * pow(CAST(COALESCE(ts.Max_ERP, CAST(d.eirp AS DOUBLE)) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN TRY_CAST(d.height AS DOUBLE) > 0 THEN TRY_CAST(d.height AS DOUBLE) ELSE 0 END / 100.0)
        WHEN ts.Mode = 'Digital TV' AND CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, CAST(d.frequency AS BIGINT)) AS BIGINT) >= 300000000 THEN 
            9 * pow(CAST(COALESCE(ts.Max_ERP, CAST(d.eirp AS DOUBLE)) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN TRY_CAST(d.height AS DOUBLE) > 0 THEN TRY_CAST(d.height AS DOUBLE) ELSE 0 END / 100.0)
        ELSE NULL
    END AS estimated_range_km

FROM staging.acma_spectra_device_details d
LEFT JOIN staging.acma_spectra_licence sl
    ON CAST(d.licence_no AS VARCHAR) = CAST(sl.licence_no AS VARCHAR)
-- Join to Broadcast Tech_spec using tech_spec_id
LEFT JOIN (
    SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER(PARTITION BY Tech_Spec_ID ORDER BY Date_Determined DESC) as rn
        FROM staging.acma_broadcast_tech_spec
    ) WHERE rn = 1
) ts 
    ON CAST(d.tech_spec_id AS VARCHAR) = CAST(ts.tech_spec_id AS VARCHAR);
