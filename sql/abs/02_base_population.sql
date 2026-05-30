-- 5. Create and Populate base population classes
CREATE SCHEMA IF NOT EXISTS conform;

-- LGA Population from Census 2021 (G01, G02, G46)
CREATE OR REPLACE TABLE conform.abs_lga_population AS
WITH g01_base AS (
    SELECT 
        REGION AS lga_code,
        TIME_PERIOD AS year,
        SUM(CASE WHEN PCHAR = 'P_1' THEN OBS_VALUE ELSE 0 END) AS total_population,
        SUM(CASE WHEN PCHAR IN ('15_19', '20_24', '25_34', '35_44', '45_54', '55_64') THEN OBS_VALUE ELSE 0 END) AS working_age_population
    FROM staging.abs_data_c21_g01_lga_2021
    WHERE SEXP = 3 
    GROUP BY REGION, TIME_PERIOD
),
g02_base AS (
    SELECT
        REGION AS lga_code,
        MAX(CASE WHEN "Median/Average" = 'Median age of persons' THEN OBS_VALUE ELSE NULL END) AS median_age,
        MAX(CASE WHEN "Median/Average" = 'Median total household income ($/weekly)' THEN OBS_VALUE ELSE NULL END) AS median_household_income
    FROM staging.abs_data_c21_g02_lga_2021
    GROUP BY REGION
),
g46_base AS (
    -- Unemployment Rate = (Unemployed Total / Total Labour Force) * 100
    SELECT
        REGION AS lga_code,
        CAST(SUM(CASE WHEN "Labour force status" = 'Unemployed Total' THEN OBS_VALUE ELSE 0 END) AS DOUBLE) / 
        NULLIF(SUM(CASE WHEN "Labour force status" = 'Total Labour Force' THEN OBS_VALUE ELSE 0 END), 0) * 100 AS unemployment_rate
    FROM staging.abs_data_c21_g46_lga_2021
    WHERE SEXP = 3
    GROUP BY REGION
),
seifa_base AS (
    -- Socio-economic indices (Census 2021)
    SELECT
        LGA_2021 AS lga_code,
        MAX(CASE WHEN "Index Type" = 'Index of Relative Socio-economic Disadvantage' AND "Measure" = 'Score' THEN OBS_VALUE ELSE NULL END) AS seifa_irsd_score,
        MAX(CASE WHEN "Index Type" = 'Index of Relative Socio-economic Disadvantage' AND "Measure" = 'Rank within Australia - Decile' THEN OBS_VALUE ELSE NULL END) AS seifa_irsd_decile
    FROM staging.abs_data_abs_seifa2021_lga_2021
    GROUP BY 1
)
SELECT 
    g1.lga_code,
    g1.year,
    g1.total_population,
    g1.working_age_population,
    CAST(g1.working_age_population AS DOUBLE) / NULLIF(g1.total_population, 0) AS working_age_pct,
    g2.median_age,
    g2.median_household_income,
    g4.unemployment_rate,
    s.seifa_irsd_score,
    s.seifa_irsd_decile,
    NULL AS population_density,
    NULL AS area_sqkm
FROM g01_base g1
LEFT JOIN g02_base g2 ON g1.lga_code = g2.lga_code
LEFT JOIN g46_base g4 ON g1.lga_code = g4.lga_code
LEFT JOIN seifa_base s ON g1.lga_code = s.lga_code;


-- Macroeconomic Indicators (Annual)
-- Aggregates monthly/quarterly data to annual baseline
CREATE OR REPLACE TABLE conform.abs_macro_indicators AS
WITH cpi_annual AS (
    SELECT 
        CAST(SUBSTR(TIME_PERIOD, 1, 4) AS INTEGER) AS year,
        AVG(OBS_VALUE) AS avg_cpi
    FROM staging.abs_data_cpi_2021
    WHERE "Index_1" = 'All groups CPI'
    GROUP BY 1
),
gdp_annual AS (
    SELECT 
        CAST(SUBSTR(TIME_PERIOD, 1, 4) AS INTEGER) AS year,
        SUM(OBS_VALUE) AS total_gdp_m -- Millions
    FROM staging.abs_data_ana_exp_2021
    WHERE "Measure_1" = 'Current prices' 
      AND "Adjustment Type" = 'Original'
      AND "Data Item" = 'Gross domestic product'
    GROUP BY 1
)
SELECT 
    c.year,
    c.avg_cpi,
    g.total_gdp_m
FROM cpi_annual c
JOIN gdp_annual g ON c.year = g.year;


-- SAL Population from Census 2021
CREATE OR REPLACE TABLE conform.abs_sal_population AS
WITH g01_base AS (
    SELECT 
        REGION AS sal_code,
        TIME_PERIOD AS census_year,
        SUM(CASE WHEN PCHAR = 'P_1' THEN OBS_VALUE ELSE 0 END) AS total_population,
        SUM(CASE WHEN PCHAR IN ('15_19', '20_24', '25_34', '35_44', '45_54', '55_64') THEN OBS_VALUE ELSE 0 END) AS working_age_population
    FROM staging.abs_data_c21_g01_sal_2021
    WHERE SEXP = 3
    GROUP BY REGION, TIME_PERIOD
),
g02_base AS (
    SELECT
        REGION AS sal_code,
        MAX(CASE WHEN "Median/Average" = 'Median age of persons' THEN OBS_VALUE ELSE NULL END) AS median_age,
        MAX(CASE WHEN "Median/Average" = 'Median total household income ($/weekly)' THEN OBS_VALUE ELSE NULL END) AS median_household_income
    FROM staging.abs_data_c21_g02_sal_2021
    GROUP BY REGION
)
SELECT 
    CAST(g1.sal_code AS TEXT) as sal_code,
    g1.census_year,
    g1.total_population,
    g1.working_age_population,
    CAST(g1.working_age_population AS DOUBLE) / NULLIF(g1.total_population, 0) AS working_age_pct,
    g2.median_age,
    g2.median_household_income,
    NULL AS population_density,
    NULL AS area_sqkm
FROM g01_base g1
LEFT JOIN g02_base g2 ON g1.sal_code = g2.sal_code;
