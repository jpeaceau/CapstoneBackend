-- Create a view for CoopBoost training: LGA level features + License activity
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE VIEW mart.vw_license_prediction_training AS
WITH yearly_intervals AS (
    SELECT DISTINCT lga_code, year FROM conform.abs_lga_population
),
acma_stock AS (
    SELECT 
        y.lga_code,
        y.year,
        -- Scrutiny: Broadcasting-exclusive stock (Superior for first-time entry)
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND l.is_broadcasting = true THEN l.licence_no END) AS existing_bc_license_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND l.is_broadcasting = true THEN l.client_no END) AS existing_bc_client_count,
        
        -- Scrutiny: Total license stock (Contextual signal for expansion stability)
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.licence_no END) AS total_existing_license_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.client_no END) AS total_existing_client_count,
        
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN t.device_id END) AS existing_transmitter_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND t.site_id IS NOT NULL THEN t.site_id END) AS existing_site_count,

        -- Scrutiny: Social/Governance stock (ACNC/BSL Flags as binary predictors)
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND a.abn IS NOT NULL THEN 1 ELSE 0 END) AS has_acnc_registered_client,
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND b.is_community = true THEN 1 ELSE 0 END) AS has_community_bsl_presence,
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND b.is_commercial = true THEN 1 ELSE 0 END) AS has_commercial_bsl_presence

    FROM yearly_intervals y
    CROSS JOIN conform.dim_transmitter t
    JOIN conform.dim_licence l ON t.client_no = l.client_no
    JOIN conform.dim_client c ON l.client_no = c.client_no
    LEFT JOIN conform.acnc_entity a ON c.abn = a.abn
    LEFT JOIN conform.client_bsl_flags b ON l.client_no = b.client_no
    WHERE t.primary_lga_code = y.lga_code
    GROUP BY 1, 2
),
license_activity AS (
    -- Differentiate between growth mechanisms in Reality:
    -- 1. 'First-Time Entry': The first ever broadcasting license for a client in this LGA.
    -- 2. 'Expansion/Multi-License': Subsequent distinct licenses issued in the same LGA.
    WITH lga_client_history AS (
        SELECT 
            t.primary_lga_code AS lga_code,
            l.client_no,
            SPLIT_PART(l.licence_no, '/', 1) AS base_licence_no,
            l.date_issued,
            -- Determine if this is the first base license this client ever received in this LGA
            ROW_NUMBER() OVER(PARTITION BY t.primary_lga_code, l.client_no ORDER BY l.date_issued ASC) as client_lga_rank
        FROM conform.dim_licence l
        JOIN conform.dim_transmitter t ON l.client_no = t.client_no
        WHERE l.is_broadcasting = true
          AND t.primary_lga_code IS NOT NULL
          AND l.date_issued IS NOT NULL
    )
    SELECT 
        lga_code,
        EXTRACT(YEAR FROM date_issued) AS issued_year,
        
        -- Target 1: New Client Presence (First time this client enters this LGA)
        COUNT(DISTINCT CASE WHEN client_lga_rank = 1 THEN client_no END) AS new_client_entries,
            
        -- Target 2: Expansion (Client already has 1+ licenses here, but gets a new base license number)
        COUNT(DISTINCT CASE WHEN client_lga_rank > 1 THEN base_licence_no END) AS client_expansions
            
    FROM lga_client_history
    GROUP BY 1, 2
),
lga_features AS (
    SELECT 
        p.lga_code,
        p.year,
        p.total_population,
        p.working_age_population,
        p.working_age_pct,
        p.median_age,
        p.median_household_income,
        p.unemployment_rate,
        p.seifa_irsd_score,
        p.seifa_irsd_decile,
        
        m.avg_cpi,
        m.total_gdp_m,
        
        COALESCE(s.existing_bc_license_count, 0) AS existing_bc_license_count,
        COALESCE(s.existing_bc_client_count, 0) AS existing_bc_client_count,
        COALESCE(s.total_existing_license_count, 0) AS total_existing_license_count,
        COALESCE(s.total_existing_client_count, 0) AS total_existing_client_count,
        COALESCE(s.existing_transmitter_count, 0) AS existing_transmitter_count,
        COALESCE(s.existing_site_count, 0) AS existing_site_count,
        
        -- New Qualitative Flags
        COALESCE(s.has_acnc_registered_client, 0) AS has_acnc_registered_client,
        COALESCE(s.has_community_bsl_presence, 0) AS has_community_bsl_presence,
        COALESCE(s.has_commercial_bsl_presence, 0) AS has_commercial_bsl_presence,
        
        -- New Exotic Features
        asx.avg_asx_200,
        gold.avg_gold_price,
        btc.avg_bitcoin_price, -- New crypto dimension
        steam.est_steam_users_aus,
        COALESCE(ba.total_building_approvals, 0) AS total_building_approvals

    FROM conform.abs_lga_population p
    LEFT JOIN conform.abs_macro_indicators m ON p.year = m.year
    LEFT JOIN acma_stock s ON p.lga_code = s.lga_code AND p.year = s.year
    
    -- Joins for exotic data
    LEFT JOIN staging.exotic_asx asx ON p.year = asx.year
    LEFT JOIN staging.exotic_gold gold ON p.year = gold.year
    LEFT JOIN staging.exotic_btc btc ON p.year = btc.year
    LEFT JOIN staging.exotic_steam steam ON p.year = steam.year
    LEFT JOIN staging.exotic_building_approvals ba 
        ON CAST(p.lga_code AS VARCHAR) = CAST(ba.lga_code AS VARCHAR) 
        AND p.year = ba.year
)
SELECT 
    f.*,
    COALESCE(l.new_client_entries, 0) AS target_new_entries,
    COALESCE(l.client_expansions, 0) AS target_expansions,
    CASE WHEN COALESCE(l.new_client_entries, 0) > 0 THEN 1 ELSE 0 END AS target_has_new_entry,
    CASE WHEN COALESCE(l.client_expansions, 0) > 0 THEN 1 ELSE 0 END AS target_has_expansion
FROM lga_features f
LEFT JOIN license_activity l ON f.lga_code = l.lga_code AND f.year = l.issued_year
WHERE TRY_CAST(f.lga_code AS BIGINT) IS NOT NULL;
