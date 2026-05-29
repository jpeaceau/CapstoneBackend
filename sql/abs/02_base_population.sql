-- 5. Create and Populate base population classes
CREATE SCHEMA IF NOT EXISTS conform;

-- LGA Population from Census 2021 (G01 and G02)
CREATE OR REPLACE TABLE conform.abs_lga_population AS
WITH g01_base AS (
    -- Total population and Working Age (15-64)
    SELECT 
        REGION AS lga_code,
        TIME_PERIOD AS year,
        SUM(CASE WHEN PCHAR = 'P_1' THEN OBS_VALUE ELSE 0 END) AS total_population,
        SUM(CASE WHEN PCHAR IN ('15_19', '20_24', '25_34', '35_44', '45_54', '55_64') THEN OBS_VALUE ELSE 0 END) AS working_age_population
    FROM staging.abs_data_c21_g01_lga_2021
    WHERE SEXP = 3 -- Persons (Both sexes)
    GROUP BY REGION, TIME_PERIOD
),
g02_base AS (
    -- Medians
    SELECT
        REGION AS lga_code,
        MAX(CASE WHEN "Median/Average" = 'Median age of persons' THEN OBS_VALUE ELSE NULL END) AS median_age,
        MAX(CASE WHEN "Median/Average" = 'Median total household income ($/weekly)' THEN OBS_VALUE ELSE NULL END) AS median_household_income
    FROM staging.abs_data_c21_g02_lga_2021
    GROUP BY REGION
)
SELECT 
    g1.lga_code,
    g1.year,
    g1.total_population,
    g1.working_age_population,
    CAST(g1.working_age_population AS DOUBLE) / NULLIF(g1.total_population, 0) AS working_age_pct,
    g2.median_age,
    g2.median_household_income,
    -- Add placeholders for other columns expected in dict
    NULL AS population_density,
    NULL AS median_age_male,
    NULL AS median_age_female,
    NULL AS unemployment_rate,
    NULL AS area_sqkm
FROM g01_base g1
LEFT JOIN g02_base g2 ON g1.lga_code = g2.lga_code;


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
    NULL AS median_age_male,
    NULL AS median_age_female,
    NULL AS area_sqkm
FROM g01_base g1
LEFT JOIN g02_base g2 ON g1.sal_code = g2.sal_code;
