"""Orchestration for a full system reset and fresh build."""

import logging
import shutil
from pathlib import Path

from cbf_common import db
from cbf_common.config import settings
from cbf_etl.stage import fetchers, extractors
from cbf_etl.cbf_loader import load_cbf_applications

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
    
    abs_dir = settings.source_dir / "abs"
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

    # --- Phase: 8-Step Data Pipeline ---
    try:
        with db.connect() as con:
            con.execute("INSTALL spatial; LOAD spatial;")
            
            # Helper for staging
            con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
            con.execute(f"CREATE OR REPLACE TABLE staging.acnc_raw AS SELECT * FROM read_csv_auto('{acnc_csv}');")
            if spectra_extract_dir.exists():
                for csv_path in spectra_extract_dir.glob("**/*.csv"):
                    table_name = f"acma_spectra_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true);")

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
            log.info("Step 3: Creating GeoParquet files... (Handled by spatial updater script / manual load)")
            
            # Steps 4, 5, 7, 8: ABS population, spatial junctions, and weighted population
            log.info("Executing ABS queries (Spatial junctions, population weights)...")
            db.execute_sql_dir(con, "sql/abs")
            
        log.info("RESET pipeline completed successfully.")
        return True
    except Exception as e:
        log.error(f"RESET pipeline failed: {e}")
        return False
