import duckdb
import glob
import sys
import re

print("Building DuckDB Database")

#Locate required files
try:
    sal_file = glob.glob('/app/data/sal_*.parquet')[0]
    lga_file = glob.glob('/app/data/lga_*.parquet')[0]
    concordance_file = '/app/data/abs_sal_lga_concordance.csv'
except IndexError:
    print("Error: Could not find required files in the /data folder.")
    sys.exit(1)

#Extracting LGA Year
try:
    lga_year_str = re.search(r'\d{4}', lga_file).group()
    lga_start_date = f"'{lga_year_str}-01-01'" 
except AttributeError:
    lga_start_date = "'2021-01-01'"

#Connect to DuckDB
db_path = '/app/data/geographic_model.duckdb'
conn = duckdb.connect(db_path)

#Build the ABSSuburb Table
print("Building ABSSuburb table")
conn.execute(f"""
    CREATE OR REPLACE TABLE ABSSuburb AS
    SELECT DISTINCT
        salCode,
        salName,
        'ASGS Edition 3' AS asgsEdition,
        CAST({lga_start_date} AS DATE) AS lgaStartDate,
        state,
        areaSqkm,
        false AS isRemainder
    FROM read_parquet('{sal_file}')
""")

#Build the LGARegion Table 
print("Building LGARegion table")
conn.execute(f"""
    CREATE OR REPLACE TABLE LGARegion AS
    SELECT DISTINCT
        lgaCode,
        lgaName,
        state
    FROM read_parquet('{lga_file}')
""")

#Build SalLgaConcordance Table 
print("Building SalLgaConcordance table")
conn.execute(f"""
    CREATE OR REPLACE TABLE SalLgaConcordance AS
    SELECT 
        salCode, 
        lgaCode, 
        areaWeightPctRaw, 
        areaWeightPctApplied
    FROM read_csv_auto('{concordance_file}')
""")

#Building Radial Bridge tables
print("Building Radial Bridge tables")
conn.execute("""
    CREATE OR REPLACE TABLE DeviceSalRange AS
    SELECT sddid, salCode FROM read_csv_auto('/app/data/DeviceSalRange.csv')
""")
conn.execute("""
    CREATE OR REPLACE TABLE DeviceLgaRange AS
    SELECT sddid, lgaCode FROM read_csv_auto('/app/data/DeviceLgaRange.csv')
""")

#Export for Power BI
print("Exporting tables to CSV for Power BI")
conn.execute("COPY ABSSuburb TO '/app/data/Dim_ABSSuburb.csv' (HEADER, DELIMITER ',')")
conn.execute("COPY LGARegion TO '/app/data/Dim_LGARegion.csv' (HEADER, DELIMITER ',')")
conn.execute("COPY SalLgaConcordance TO '/app/data/Fact_Concordance.csv' (HEADER, DELIMITER ',')")

conn.execute("COPY DeviceSalRange TO '/app/data/Bridge_DeviceSalRange.csv' (HEADER, DELIMITER ',')")
conn.execute("COPY DeviceLgaRange TO '/app/data/Bridge_DeviceLgaRange.csv' (HEADER, DELIMITER ',')")

conn.close()
print("DuckDB build complete")