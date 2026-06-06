import duckdb
import os

db = duckdb.connect(':memory:')
db.execute("CREATE SCHEMA staging;")
db.execute("CREATE TABLE staging.acma_spectra_licence AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/licence.csv', all_varchar=True);")
db.execute("CREATE TABLE staging.acma_spectra_device_details AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/device_details.csv', all_varchar=True);")
db.execute("CREATE TABLE staging.acma_spectra_licence_status AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/licence_status.csv', all_varchar=True);")
db.execute("CREATE TABLE staging.acma_spectra_bsl AS SELECT * FROM read_csv_auto('data/source/acma/spectra_extract/bsl.csv', all_varchar=True);")
db.execute("CREATE TABLE staging.acma_broadcast_licence (Licence_No VARCHAR, Licence_Type VARCHAR, Licence_Sub_Type VARCHAR, Callsign VARCHAR);")
db.execute("CREATE TABLE staging.acma_broadcast_tech_spec (Tech_Spec_ID VARCHAR, Carrier_Frequency BIGINT, Assign_Frequency BIGINT, Mode VARCHAR, Max_ERP DOUBLE, Date_Determined DATE);")

def run_sql(filename):
    with open(filename, 'r') as f:
        sql = f.read()
    for stmt in sql.split(';'):
        if stmt.strip():
            db.execute(stmt)

run_sql('sql/acma/04_dim_licence.sql')
run_sql('sql/acma/02_dim_transmitter.sql')

# 1. Check for duplicates in dim_licence
print("--- Duplicates in dim_licence (base number level) ---")
res = db.execute("SELECT licence_no, count(*) FROM conform.dim_licence GROUP BY 1 HAVING count(*) > 1").fetchall()
print(f"Total base numbers with duplicates: {len(res)}")

# 2. Check for duplicates in dim_transmitter
print("\n--- Duplicates in dim_transmitter (device ID level) ---")
res = db.execute("SELECT device_id, count(*) FROM conform.dim_transmitter GROUP BY 1 HAVING count(*) > 1").fetchall()
print(f"Total device IDs with duplicates: {len(res)}")

# 3. Check join result - should be 1 record per device
print("\n--- Join stats ---")
total_devices = db.execute("SELECT count(*) FROM conform.dim_transmitter").fetchone()[0]
joined_records = db.execute("""
    SELECT count(*) 
    FROM conform.dim_transmitter t
    LEFT JOIN conform.dim_licence l ON t.licence_no = l.licence_no
""").fetchone()[0]
print(f"Total devices: {total_devices}")
print(f"Total records after join: {joined_records}")

if total_devices != joined_records:
    print("WARNING: Join is still causing a Cartesian product!")
else:
    print("SUCCESS: Join is clean (1:1 per transmitter).")
