import duckdb

db = duckdb.connect(':memory:')
db.execute("CREATE SCHEMA staging;")
db.execute("CREATE TABLE staging.acma_spectra_licence AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/licence.csv', all_varchar=True);")
db.execute("CREATE TABLE staging.acma_spectra_device_details AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/device_details.csv', all_varchar=True);")

# 1. Investigate dim_licence duplicates (sub-licenses)
print("--- Sub-licenses for duplicate base numbers in Licence table ---")
db.execute("""
    SELECT 
        SPLIT_PART(LICENCE_NO, '/', 1) as base_no,
        count(*) as record_count,
        list(LICENCE_NO) as original_nos
    FROM staging.acma_spectra_licence
    GROUP BY 1
    HAVING count(*) > 1
    LIMIT 5
""")
res = db.fetchall()
for row in res:
    print(row)

# 2. Investigate dim_transmitter duplicates (multiple devices)
print("\n--- Devices for duplicate base numbers in Device table ---")
db.execute("""
    SELECT 
        SPLIT_PART(LICENCE_NO, '/', 1) as base_no,
        count(*) as device_count,
        count(DISTINCT SDD_ID) as distinct_devices
    FROM staging.acma_spectra_device_details
    GROUP BY 1
    HAVING count(*) > 1
    LIMIT 5
""")
res = db.fetchall()
for row in res:
    print(row)

# 3. Check a specific example of overlap
print("\n--- Overlap example for a single base_no ---")
example_no = '11689918' # From previous run
print(f"Details for base_no: {example_no}")
db.execute(f"SELECT LICENCE_NO, STATUS_TEXT FROM staging.acma_spectra_licence WHERE LICENCE_NO LIKE '{example_no}%'")
print("Licences:", db.fetchall())
db.execute(f"SELECT SDD_ID, LICENCE_NO FROM staging.acma_spectra_device_details WHERE LICENCE_NO LIKE '{example_no}%'")
print("Devices:", db.fetchall())
