-- Create a view for CoopBoost training: LGA level features + License activity
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE VIEW mart.vw_license_prediction_training AS
WITH yearly_intervals AS (
    -- Get all LGA/Year combinations we have population data for
    SELECT DISTINCT lga_code, year FROM conform.abs_lga_population
),
acma_stock AS (
    -- For every LGA/Year, calculate the state of play at the START of that year
    -- (i.e. everything issued BEFORE Jan 1st of that year)
    SELECT 
        y.lga_code,
        y.year,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.licence_no END) AS existing_license_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN t.device_id END) AS existing_transmitter_count,
        COUNT(DISTINCT CASE WHEN l.date_issued < CAST(y.year || '-01-01' AS DATE) THEN l.client_no END) AS existing_client_count
    FROM yearly_intervals y
    CROSS JOIN conform.dim_transmitter t
    JOIN conform.dim_licence l ON t.client_no = l.client_no
    WHERE t.primary_lga_code = y.lga_code
    GROUP BY 1, 2
),
license_counts AS (
    -- The target: New licenses issued DURING the year
    SELECT 
        t.primary_lga_code AS lga_code,
        EXTRACT(YEAR FROM l.date_issued) AS issued_year,
        COUNT(DISTINCT l.licence_no) AS licenses_issued
    FROM conform.dim_licence l
    JOIN conform.dim_transmitter t ON l.client_no = t.client_no
    WHERE l.is_broadcasting = true
      AND t.primary_lga_code IS NOT NULL
      AND l.date_issued IS NOT NULL
    GROUP BY 1, 2
),
lga_features AS (
    SELECT 
        p.*,
        m.avg_cpi,
        m.total_gdp_m,
        COALESCE(s.existing_license_count, 0) AS existing_license_count,
        COALESCE(s.existing_transmitter_count, 0) AS existing_transmitter_count,
        COALESCE(s.existing_client_count, 0) AS existing_client_count
    FROM conform.abs_lga_population p
    LEFT JOIN conform.abs_macro_indicators m ON p.year = m.year
    LEFT JOIN acma_stock s ON p.lga_code = s.lga_code AND p.year = s.year
)
SELECT 
    f.*,
    COALESCE(l.licenses_issued, 0) AS target_licenses_issued,
    CASE WHEN COALESCE(l.licenses_issued, 0) > 0 THEN 1 ELSE 0 END AS target_has_new_license
FROM lga_features f
LEFT JOIN license_counts l ON f.lga_code = l.lga_code AND f.year = l.issued_year;
