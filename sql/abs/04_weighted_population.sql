-- 8. Create the weighed population classes (derived classes) 
CREATE SCHEMA IF NOT EXISTS mart;

-- Note: In a complete implementation, these tables would join against actual ABS population data (AbsLgaPopulation, AbsSalPopulation).
-- Since we are missing the raw ABS population CSVs in this environment, we create the table structures
-- and use placeholders for the population metrics, explicitly applying the piecewise area weights.

CREATE OR REPLACE TABLE mart.device_reach_lga_population AS
SELECT
    r.sdd_id,
    p.year,
    
    -- Apply Piecewise Thresholds (ADR-0021) and multiply by actual population
    SUM(
        p.total_population * 
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_total_population,
    
    SUM(
        p.working_age_population * 
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_working_age_population,

    -- Weighted Median Age (Weighted by LGA population contribution to the device reach)
    SUM(p.median_age * (p.total_population * r.area_coverage_pct)) / NULLIF(SUM(p.total_population * r.area_coverage_pct), 0) AS est_pop_weighted_median_age,
    
    -- Weighted Median HH Income
    SUM(p.median_household_income * (p.total_population * r.area_coverage_pct)) / NULLIF(SUM(p.total_population * r.area_coverage_pct), 0) AS est_pop_weighted_median_hh_income,
    
    AVG(p.unemployment_rate) AS est_unemployment_rate,
    
    COUNT(DISTINCT r.lga_code) AS lga_count,
    
    -- Fragmentation logic
    CASE WHEN COUNT(DISTINCT r.lga_code) > 3 THEN true ELSE false END AS is_reach_fragmented,
    (COUNT(DISTINCT r.lga_code) / NULLIF(SUM(r.area_coverage_pct), 0)) AS fragmentation_index
    
FROM conform.est_lga_in_range r
JOIN conform.abs_lga_population p ON r.lga_code = p.lga_code
GROUP BY r.sdd_id, p.year;


CREATE OR REPLACE TABLE mart.device_reach_sal_population AS
SELECT
    r.sdd_id,
    p.census_year,
    
    SUM(
        p.total_population * 
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_total_population,
    
    SUM(
        p.working_age_population * 
        CASE 
            WHEN r.area_coverage_pct < 0.05 THEN 0.0
            WHEN r.area_coverage_pct > 0.85 THEN 1.0
            ELSE r.area_coverage_pct 
        END
    ) AS est_working_age_population,

    SUM(p.median_age * (p.total_population * r.area_coverage_pct)) / NULLIF(SUM(p.total_population * r.area_coverage_pct), 0) AS est_pop_weighted_median_age,
    SUM(p.median_household_income * (p.total_population * r.area_coverage_pct)) / NULLIF(SUM(p.total_population * r.area_coverage_pct), 0) AS est_pop_weighted_median_hh_income,
    
    COUNT(DISTINCT r.sal_code) AS sal_count
    
FROM conform.est_abs_suburbs_in_range r
JOIN conform.abs_sal_population p ON r.sal_code = p.sal_code
GROUP BY r.sdd_id, p.census_year;
