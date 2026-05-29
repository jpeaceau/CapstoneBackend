import duckdb
con = duckdb.connect('/home/hotprotato/Desktop/CapstoneBackend/data/master.duckdb')
res = con.execute("""
    SELECT 
        d.frequency as spectra_freq, 
        ts.Carrier_Frequency as broadcast_freq,
        d.tech_spec_id
    FROM staging.acma_spectra_device_details d 
    JOIN staging.acma_broadcast_tech_spec ts ON CAST(d.tech_spec_id AS VARCHAR) = CAST(ts.tech_spec_id AS VARCHAR)
    WHERE d.frequency != ts.Carrier_Frequency
    LIMIT 20;
""").fetchall()
for row in res:
    print(row)
