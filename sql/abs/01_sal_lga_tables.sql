-- 1. Create the Sal and Lga tables from the spatial data
CREATE SCHEMA IF NOT EXISTS conform;

-- The spatial processing script output parquet files which we can read directly
-- We use dynamic paths, but since DuckDB executes from Python, we can't easily glob in pure SQL here without extensions
-- So we rely on the Python orchestrator or assume standard naming if we renamed them.
-- Alternatively, we can let Python handle this part if globbing is needed, but we'll use a placeholder or read from a known path.

-- To make it robust, we'll let the Python spatial script also create the ABSSuburb and LGARegion tables, 
-- or we do it via a known alias like 'sal_latest.parquet' if we rename it.

-- Let's update `process_spatial.py` to create ABSSuburb and LGARegion since it already has the globbing logic and the Parquet files loaded.
