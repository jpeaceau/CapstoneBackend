"""Orchestration for a full system reset and fresh build."""

import logging
import shutil
from pathlib import Path

from cbf_common import db
from cbf_common.config import settings
from cbf_etl.stage import fetchers, extractors
from cbf_etl.cbf_loader import load_cbf_applications
from cbf_etl.spatial import process_spatial
from cbf_etl.stage import abs_api

log = logging.getLogger(__name__)

def cleanup_all():
    """Wipe all database and geographic artefacts."""
    log.warning("RESET: Wiping all database and geographical artefacts...")
    
    if settings.master_db_path.exists():
        settings.master_db_path.unlink()
    
    if settings.geo_dir.exists():
        for f in settings.geo_dir.glob("*.parquet"):
            f.unlink()
            
    acma_dir = settings.source_dir / "acma"
    if acma_dir.exists():
        for d in ["broadcast_extract", "spectra_extract"]:
            path = acma_dir / d
            if path.exists():
                shutil.rmtree(path)
    
    abs_dir = settings.source_dir / "abs_geo_raw"
    if abs_dir.exists():
        shutil.rmtree(abs_dir)

def run_reset() -> bool:
    """Execute the full 8-step pipeline from scratch."""
    log.info("Starting RESET pipeline...")
    cleanup_all()

    # --- Phase: Download & Extract ---
    log.info("Phase: Downloading source data...")
    if not fetchers.fetch_all(force=True, update_lga=True, update_sal=True):
        log.error("Failed to fetch all data.")
        return False

    acma_zip = settings.source_dir / "acma" / "BroadcastTransmitterAccess.zip"
    acnc_csv = settings.source_dir / "acnc" / "charity_register.csv"
    spectra_zip = settings.source_dir / "acma" / "spectra_rrl.zip"

    # Extract ACMA
    extract_dir = settings.source_dir / "acma" / "broadcast_extract"
    extractors.unzip_file(acma_zip, extract_dir)
    spectra_extract_dir = settings.source_dir / "acma" / "spectra_extract"
    if spectra_zip.exists():
        extractors.unzip_file(spectra_zip, spectra_extract_dir)

    mdb_file = extract_dir / "BroadcastTransmitterAccess.mdb"
    mdb_csv_dir = extract_dir / "csv"
    if mdb_file.exists():
        extractors.extract_mdb_tables(mdb_file, mdb_csv_dir)

    # Extract ABS
    log.info("Phase: Extracting ABS spatial data...")
    for struct in ["lga", "sal"]:
        abs_zip = settings.source_dir / "abs_geo_raw" / f"{struct}_latest.zip"
        if abs_zip.exists():
            abs_extract_dir = settings.source_dir / "abs_geo_raw" / f"{struct}_extract"
            if abs_extract_dir.exists():
                shutil.rmtree(abs_extract_dir)
            extractors.unzip_file(abs_zip, abs_extract_dir)
            # Remove zip after extraction to save space
            log.info(f"Removing {abs_zip} after extraction...")
            abs_zip.unlink()

    # --- Phase: 8-Step Data Pipeline ---
    try:
        with db.connect() as con:
            con.execute("INSTALL spatial;")
            con.execute("LOAD spatial;")
            
            # Helper for staging
            con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
            con.execute(f"CREATE OR REPLACE TABLE staging.acnc_raw AS SELECT * FROM read_csv_auto('{acnc_csv}');")
            
            # ABS metadata
            # We don't have the returned tuple from fetch_all, but we can look it up or set a placeholder
            # For a true full reset, the metadata is best tracked via the scraper or we can parse the filenames
            # For now, let's assume '3' and '2025-07-01' or parse from the zip filename if needed.
            # In process_spatial we can also parse the filename directly.
            
            if spectra_extract_dir.exists():
                for csv_path in spectra_extract_dir.glob("**/*.csv"):
                    table_name = f"acma_spectra_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true, sample_size=-1);")

            if mdb_csv_dir.exists():
                broadcast_files = list(mdb_csv_dir.rglob("*.[cC][sS][vV]")) + list(mdb_csv_dir.rglob("*.csv")) + list(mdb_csv_dir.rglob("*.CSV"))
                broadcast_files = list(set(broadcast_files)) # deduplicate
                log.info(f"Loading {len(broadcast_files)} broadcast CSVs into DuckDB...")
                for csv_path in broadcast_files:
                    table_name = f"acma_broadcast_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true, sample_size=-1);")
                
                # Cleanup temporary CSVs after loading
                log.info("Cleaning up temporary broadcast CSVs...")
                shutil.rmtree(mdb_csv_dir)

            # Load all downloaded ABS population data into staging
            abs_pop_dir = settings.source_dir / "abs_population"
            if abs_pop_dir.exists():
                for csv_path in abs_pop_dir.glob("*.csv"):
                    table_name = f"abs_data_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', sample_size=-1, max_line_size=32000002);")

            # Step 1: Create ACMA classes
            # Step 6: Create estimatedEffectRangeKm for DeviceDetails
            log.info("Executing ACMA queries (Client, Licence, Site, Transmitter)...")
            db.execute_sql_dir(con, "sql/acma")

            # Step 2: Join ACMA data with ACNC data
            log.info("Executing ACNC queries (Joins)...")
            db.execute_sql_dir(con, "sql/acnc")
            
            # Step 2b: Load CBF Applications
            load_cbf_applications(con)

            # Step 3: Create GeoParquet files
            log.info("Step 3: Creating GeoParquet files from raw spatial data...")
            process_spatial.convert_shapefiles_to_parquet(con)
            
            # Note: We expect the GeoParquet files to be present in data/geo/ now.
            # Step 3b: Run spatial processing to generate concordance and map devices
            process_spatial.run_generate_concordance(con)
            process_spatial.run_process_devices(con)
            process_spatial.run_calculate_coverage(con)
            
            # Steps 4, 5, 7, 8: ABS population, spatial junctions, and weighted population
            # Sync ABS Population Data FIRST (creates staging tables)
            abs_api.sync_abs_population_data(con)
            
            log.info("Executing ABS queries (Spatial junctions, population weights)...")
            db.execute_sql_dir(con, "sql/abs")
            
            # Update Audit Metadata
            db.update_audit_timestamp(con)
            
        log.info("RESET pipeline completed successfully.")
        return True
    except Exception as e:
        log.error(f"RESET pipeline failed: {e}")
        return False
