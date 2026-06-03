-- Create a view for analytical training: LGA level features + License activity
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE VIEW mart.vw_license_prediction_training AS
WITH yearly_intervals AS (
    -- EXPANDED: Generate a full decade of intervals to capture more growth events
    -- Using cross join to generate years 2017-2026
    SELECT l.lga_code, y.year
    FROM (SELECT DISTINCT lga_code FROM conform.abs_lga_population) l
    CROSS JOIN (SELECT range as year FROM range(2017, 2027)) y
),
acma_stock AS (
    SELECT 
        y.lga_code,
        y.year,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND l.is_broadcasting = true THEN l.licence_no END) AS existing_bc_license_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND l.is_broadcasting = true THEN l.client_no END) AS existing_bc_client_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.licence_no END) AS total_existing_license_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.client_no END) AS total_existing_client_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN t.device_id END) AS existing_transmitter_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND t.site_id IS NOT NULL THEN t.site_id END) AS existing_site_count,
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND a.abn IS NOT NULL THEN 1 ELSE 0 END) AS has_acnc_registered_client,
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND b.is_community = true THEN 1 ELSE 0 END) AS has_community_bsl_presence,
        MAX(CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) AND b.is_commercial = true THEN 1 ELSE 0 END) AS has_commercial_bsl_presence
    FROM yearly_intervals y
    LEFT JOIN conform.dim_transmitter t ON t.primary_lga_code = y.lga_code
    LEFT JOIN conform.dim_licence l ON t.licence_no = l.licence_no
    LEFT JOIN conform.dim_client c ON l.client_no = c.client_no
    LEFT JOIN conform.acnc_entity a ON c.abn = a.abn
    LEFT JOIN conform.client_bsl_flags b ON l.client_no = b.client_no
    GROUP BY 1, 2
),
weighted_pop_features AS (
    SELECT 
        t.primary_lga_code AS lga_code,
        y.year,
        SUM(wp.est_total_population) AS total_weighted_population,
        SUM(wp.est_working_age_population) AS total_weighted_working_age_population,
        AVG(wp.est_pop_weighted_median_age) AS avg_weighted_median_age,
        AVG(wp.est_pop_weighted_median_hh_income) AS avg_weighted_median_hh_income,
        MAX(CASE WHEN t.site_id IS NOT NULL AND wp.est_total_population IS NULL THEN 1 ELSE 0 END) AS has_site_id_no_pop
    FROM yearly_intervals y
    JOIN conform.dim_transmitter t ON t.primary_lga_code = y.lga_code
    JOIN mart.device_reach_lga_population wp ON t.device_id = wp.sdd_id
    -- Note: Since we only have 2021 weighted pop, we use it as a proxy for all years
    WHERE wp.year = 2021 
    GROUP BY 1, 2
),
license_activity AS (
    WITH raw_history AS (
        SELECT 
            t.primary_lga_code AS lga_code,
            l.client_no,
            SPLIT_PART(l.licence_no, '/', 1) AS base_licence_no,
            l.date_issued,
            MAX(t.eirp_w) as max_eirp,
            MIN(l.date_issued) OVER(PARTITION BY t.primary_lga_code, l.client_no) as entry_date
        FROM conform.dim_licence l
        JOIN conform.dim_transmitter t ON l.licence_no = t.licence_no
        WHERE l.is_broadcasting = true AND l.date_issued IS NOT NULL
        GROUP BY 1, 2, 3, 4
    ),
    client_events AS (
        SELECT 
            *,
            ROW_NUMBER() OVER(PARTITION BY lga_code, client_no ORDER BY date_issued ASC) as license_rank,
            MAX(max_eirp) OVER(PARTITION BY lga_code, client_no ORDER BY date_issued ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) as prev_max_eirp
        FROM raw_history
    )
    SELECT 
        lga_code,
        EXTRACT(YEAR FROM date_issued) AS issued_year,
        COUNT(DISTINCT CASE WHEN license_rank = 1 THEN client_no END) AS new_client_entries,
        COUNT(DISTINCT CASE 
            WHEN license_rank > 1 
             AND date_issued > entry_date + INTERVAL 90 DAY 
             AND max_eirp >= COALESCE(prev_max_eirp, 0)
            THEN base_licence_no END) AS client_expansions
    FROM client_events
    GROUP BY 1, 2
),
lga_features AS (
    SELECT 
        y.lga_code,
        y.year,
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
        COALESCE(s.has_acnc_registered_client, 0) AS has_acnc_registered_client,
        COALESCE(s.has_community_bsl_presence, 0) AS has_community_bsl_presence,
        COALESCE(s.has_commercial_bsl_presence, 0) AS has_commercial_bsl_presence,
        COALESCE(wp.total_weighted_population, 0) AS total_weighted_population,
        COALESCE(wp.total_weighted_working_age_population, 0) AS total_weighted_working_age_population,
        COALESCE(wp.avg_weighted_median_age, 0) AS avg_weighted_median_age,
        COALESCE(wp.avg_weighted_median_hh_income, 0) AS avg_weighted_median_hh_income,
        COALESCE(wp.has_site_id_no_pop, 0) AS hasSiteId,
        asx.avg_asx_200_price,
        asx.avg_asx_200_volume,
        gold.avg_gold_price_price,
        gold.avg_gold_price_volume,
        btc.avg_bitcoin_price_price,
        btc.avg_bitcoin_price_volume,
        steam.est_steam_users_aus,
        COALESCE(ba.total_building_approvals, 0) AS total_building_approvals
    FROM yearly_intervals y
    -- Population proxy: Use 2021 for all years since it is our only snapshot
    JOIN conform.abs_lga_population p ON y.lga_code = p.lga_code
    LEFT JOIN conform.abs_macro_indicators m ON y.year = m.year
    LEFT JOIN acma_stock s ON y.lga_code = s.lga_code AND y.year = s.year
    LEFT JOIN weighted_pop_features wp ON y.lga_code = wp.lga_code AND y.year = wp.year
    LEFT JOIN staging.exotic_asx asx ON y.year = asx.year
    LEFT JOIN staging.exotic_gold gold ON y.year = gold.year
    LEFT JOIN staging.exotic_btc btc ON y.year = btc.year
    LEFT JOIN staging.exotic_steam steam ON y.year = steam.year
    LEFT JOIN staging.exotic_building_approvals ba 
        ON CAST(y.lga_code AS VARCHAR) = CAST(ba.lga_code AS VARCHAR) 
        AND y.year = ba.year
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
