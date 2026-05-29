-- 8. Create the weighed population classes (derived classes) 
CREATE SCHEMA IF NOT EXISTS mart;

-- Note: In a complete implementation, these tables would join against actual ABS population data (AbsLgaPopulation, AbsSalPopulation).
-- Since we are missing the raw ABS population CSVs in this environment, we create the table structures
-- and use placeholders for the population metrics, explicitly applying the piecewise area weights.

CREATE OR REPLACE TABLE mart.device_reach_lga_population AS
SELECT
    r.sdd_id,
    -- Get the lga_start_date from the conform table
    (SELECT EXTRACT(YEAR FROM MAX(lga_start_date)) FROM conform.lga_region WHERE lga_code = r.lga_code) AS year,
    
    -- Apply Piecewise Thresholds (ADR-0021)
    -- If coverage < 5%, assume 0. If > 85%, assume 100%. Otherwise, use raw %.
    SUM(
        100000 * -- Placeholder for actual LGA total_population
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_total_population,
    
    -- Placeholders for demographic rollups
    SUM(60000 * CASE WHEN r.area_coverage_pct < 0.05 THEN 0.0 WHEN r.area_coverage_pct > 0.85 THEN 1.0 ELSE r.area_coverage_pct END) AS est_working_age_population,
    AVG(35.5) AS est_pop_weighted_median_age,
    AVG(1500.00) AS est_pop_weighted_median_hh_income,
    AVG(4.2) AS est_unemployment_rate,
    
    COUNT(DISTINCT r.lga_code) AS lga_count,
    
    -- Fragmentation logic: If reach spans many LGAs but has low coverage in most, it is highly fragmented.
    CASE WHEN COUNT(DISTINCT r.lga_code) > 3 THEN true ELSE false END AS is_reach_fragmented,
    (COUNT(DISTINCT r.lga_code) / SUM(r.area_coverage_pct)) AS fragmentation_index
    
FROM conform.est_lga_in_range r
GROUP BY r.sdd_id, year;


CREATE OR REPLACE TABLE mart.device_reach_sal_population AS
SELECT
    r.sdd_id,
    2021 AS census_year, -- Hardcoded to 2021 Census for SAL
    
    SUM(
        5000 * -- Placeholder for actual SAL total_population
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_total_population,
    
    SUM(3000 * CASE WHEN r.area_coverage_pct < 0.05 THEN 0.0 WHEN r.area_coverage_pct > 0.85 THEN 1.0 ELSE r.area_coverage_pct END) AS est_working_age_population,
    AVG(34.2) AS est_pop_weighted_median_age,
    AVG(1600.00) AS est_pop_weighted_median_hh_income,
    
    COUNT(DISTINCT r.sal_code) AS sal_count
    
FROM conform.est_abs_suburbs_in_range r
GROUP BY r.sdd_id;
