-- Join ACNC data into the client table or create the dedicated ACNCEntity table
CREATE SCHEMA IF NOT EXISTS conform;

-- 1. Create the dedicated ACNCEntity table from staging
CREATE OR REPLACE TABLE conform.acnc_entity AS
SELECT 
    "ABN" AS abn,
    "Charity_Legal_Name" AS charity_legal_name,
    "Other_Organisation_Names" AS other_organisation_names,
    'Registered' AS charity_status, -- Not in current CSV extract
    CAST("Registration_Date" AS DATE) AS registration_date,
    "Charity_Size" AS charity_size,
    false AS dgr_endorsement, -- Not in current CSV extract
    CAST(CASE WHEN "Advancing_Religion" = 'Y' THEN true ELSE false END AS BOOLEAN) AS is_advancing_religion,
    CAST(CASE WHEN "Advancing_Education" = 'Y' THEN true ELSE false END AS BOOLEAN) AS is_advancing_education,
    CAST(CASE WHEN "Advancing_Culture" = 'Y' THEN true ELSE false END AS BOOLEAN) AS is_advancing_culture,
    CAST(CASE WHEN "Advancing_social_or_public_welfare" = 'Y' THEN true ELSE false END AS BOOLEAN) AS is_advancing_social_welfare,
    CAST(CASE WHEN "PBI" = 'Y' THEN true ELSE false END AS BOOLEAN) AS is_pbi,
    CAST(CASE WHEN "Aboriginal_or_TSI" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_aboriginal_tsi,
    CAST(CASE WHEN "Females" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_females,
    CAST(CASE WHEN "Financially_Disadvantaged" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_financially_disadvantaged,
    CAST(CASE WHEN "General_Community_in_Australia" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_general_community,
    CAST(CASE WHEN "People_with_Disabilities" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_disabled,
    CAST(CASE WHEN "Rural_Regional_Remote_Communities" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_rural_regional_remote,
    CAST(CASE WHEN "People_at_risk_of_homelessness" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_religion, -- fallback mapping
    CAST(CASE WHEN "Youth" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_youth,
    CAST(CASE WHEN "Aged_Persons" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_elderly,
    CAST(CASE WHEN "Migrants_Refugees_or_Asylum_Seekers" = 'Y' THEN true ELSE false END AS BOOLEAN) AS benefits_ethnic_groups,
    current_timestamp AS last_synced
FROM staging.acnc_raw;
