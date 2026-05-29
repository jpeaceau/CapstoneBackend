CREATE SCHEMA IF NOT EXISTS conform;

-- Note: Following the device_techSpec_join_strategy.md
-- We use the Spectra device_details as the anchor, and LEFT JOIN the broadcast Tech_spec 
-- to recover the true FM/AM frequency and EIRP for community broadcasters.

CREATE OR REPLACE TABLE conform.dim_transmitter AS
SELECT
    d.sdd_id AS device_id,
    d.site_id,
    CAST(sl.client_no AS BIGINT) AS client_no,
    
    -- Prefer Broadcast specs if available, fallback to Spectra
    CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, d.frequency) AS BIGINT) AS frequency,
    
    -- Frequency Type Classification (reverting ADR-0016 in favour of existing declarations)
    CASE
        WHEN ts.Mode IS NOT NULL THEN
            CASE 
                WHEN ts.Mode = 'AM Radio' THEN 'AM'
                WHEN ts.Mode = 'FM Radio' THEN 'FM'
                WHEN ts.Mode = 'Digital Radio' THEN 'DAB+'
                WHEN ts.Mode = 'Digital TV' THEN 
                    CASE 
                        WHEN CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, d.frequency) AS BIGINT) < 300000000 THEN 'DTV-VHF'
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
    
    CAST(COALESCE(ts.Max_ERP, d.eirp) AS DOUBLE) AS eirp_w,
    CAST(d.height AS DOUBLE) AS height_m,
    
    -- Rule-of-thumb estimated range
    CASE
        WHEN ts.Mode = 'FM Radio' THEN 
            13 * pow(CAST(COALESCE(ts.Max_ERP, d.eirp) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN d.height > 0 THEN d.height ELSE 0 END / 100.0)
        WHEN ts.Mode IN ('Digital Radio', 'Digital TV') AND CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, d.frequency) AS BIGINT) < 300000000 THEN 
            11 * pow(CAST(COALESCE(ts.Max_ERP, d.eirp) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN d.height > 0 THEN d.height ELSE 0 END / 100.0)
        WHEN ts.Mode = 'Digital TV' AND CAST(COALESCE(ts.Carrier_Frequency, ts.Assign_Frequency, d.frequency) AS BIGINT) >= 300000000 THEN 
            9 * pow(CAST(COALESCE(ts.Max_ERP, d.eirp) AS DOUBLE) / 1000.0, 0.4) * sqrt(CASE WHEN d.height > 0 THEN d.height ELSE 0 END / 100.0)
        ELSE NULL
    END AS estimated_range_km

FROM staging.acma_spectra_device_details d
LEFT JOIN staging.acma_spectra_licence sl
    ON d.licence_no = sl.licence_no
-- Join to Broadcast Tech_spec using tech_spec_id
-- Deduplicate Tech_spec to prevent fan-out joins on duplicate IDs
LEFT JOIN (
    SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER(PARTITION BY Tech_Spec_ID ORDER BY Date_Determined DESC) as rn
        FROM staging.acma_broadcast_tech_spec
    ) WHERE rn = 1
) ts 
    ON CAST(d.tech_spec_id AS VARCHAR) = CAST(ts.tech_spec_id AS VARCHAR);
