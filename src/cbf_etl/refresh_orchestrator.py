"""Orchestration for an incremental update."""

import logging
import typer
import shutil
from cbf_common import db
from cbf_common.config import settings
from cbf_etl.stage import fetchers, extractors
from cbf_etl.cbf_loader import load_cbf_applications
from cbf_etl.spatial import process_spatial
from cbf_etl.stage import abs_api

log = logging.getLogger(__name__)

def get_current_lga_vintage():
    """Retrieve the current LGA vintage from the database."""
    try:
        if settings.master_db_path.exists():
            with db.connect() as con:
                res = con.execute("SELECT value FROM staging.abs_metadata WHERE key = 'lga_start_date' LIMIT 1").fetchone()
                if res:
                    return res[0]
    except Exception:
        pass
    return None

def run_refresh(force_geo: bool = False) -> bool:
    """Execute the incremental refresh pipeline.
    
    Args:
        force_geo: If True, auto-accept geographical updates without prompting.
    """
    log.info("Starting REFRESH pipeline...")

    # Check for geographic updates first
    scraper = fetchers.ABSScraper()
    lga_info = scraper.get_latest_structure_link("lga")
    
    update_geo = False
    latest_start_date = "Unknown"
    edition_year = "Unknown"
    
    if lga_info:
        url, edition_year, latest_start_date = lga_info
        log.info(f"Latest ABS LGA vintage on server: {latest_start_date}")
        
        current_vintage = get_current_lga_vintage()
        
        if current_vintage and current_vintage != latest_start_date:
            log.warning(f"New geographical data is available (Current: {current_vintage}, New: {latest_start_date}).")
            log.warning("It will take additional time to download and extract the new boundaries.")
            if force_geo or typer.confirm("Do you want to continue with updating the geographical data?", default=False):
                update_geo = True
            else:
                log.info("Skipping geographical update. Proceeding with standard refresh...")
        elif not current_vintage:
            # If we don't have a DB yet or metadata is missing
            update_geo = True

    # --- Phase: Download & Extract ---
    log.info("Phase: Downloading new source data (if changed)...")
    # update_lga/sal=update_geo ensures we only download new boundaries if user/force approved
    if not fetchers.fetch_all(force=False, update_lga=update_geo, update_sal=update_geo):
        log.error("Failed during incremental fetch.")
        return False

    # Extract ACMA (assuming zip is newer)
    acma_zip = settings.source_dir / "acma" / "BroadcastTransmitterAccess.zip"
    spectra_zip = settings.source_dir / "acma" / "spectra_rrl.zip"
    
    extract_dir = settings.source_dir / "acma" / "broadcast_extract"
    spectra_extract_dir = settings.source_dir / "acma" / "spectra_extract"
    
    if acma_zip.exists(): extractors.unzip_file(acma_zip, extract_dir)
    if spectra_zip.exists(): extractors.unzip_file(spectra_zip, spectra_extract_dir)

    mdb_file = extract_dir / "BroadcastTransmitterAccess.mdb"
    mdb_csv_dir = extract_dir / "csv"
    if mdb_file.exists():
        extractors.extract_mdb_tables(mdb_file, mdb_csv_dir)
        
    # Extract ABS if requested
    if update_geo:
        log.info("Extracting new geographic data...")
        for struct in ["lga", "sal"]:
            abs_zip = settings.source_dir / "abs_geo_raw" / f"{struct}_latest.zip"
            if abs_zip.exists():
                abs_extract_dir = settings.source_dir / "abs_geo_raw" / f"{struct}_extract"
                if abs_extract_dir.exists():
                    shutil.rmtree(abs_extract_dir)
                extractors.unzip_file(abs_zip, abs_extract_dir)
                # Cleanup zip after extraction
                abs_zip.unlink()

    # --- Phase: 8-Step Data Pipeline (Incremental) ---
    try:
        with db.connect() as con:
            con.execute("INSTALL spatial;")
            con.execute("LOAD spatial;")
            
            # Helper for staging
            acnc_csv = settings.source_dir / "acnc" / "charity_register.csv"
            con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
            con.execute(f"CREATE OR REPLACE TABLE staging.acnc_raw AS SELECT * FROM read_csv_auto('{acnc_csv}');")
            
            if spectra_extract_dir.exists():
                for csv_path in spectra_extract_dir.glob("**/*.csv"):
                    table_name = f"acma_spectra_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true, sample_size=-1);")

            if mdb_csv_dir.exists():
                broadcast_files = list(mdb_csv_dir.rglob("*.[cC][sS][vV]")) + list(mdb_csv_dir.rglob("*.csv")) + list(mdb_csv_dir.rglob("*.CSV"))
                broadcast_files = list(set(broadcast_files)) # deduplicate
                for csv_path in broadcast_files:
                    table_name = f"acma_broadcast_{csv_path.stem.lower()}"
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', ignore_errors=true, sample_size=-1);")
                
                # Cleanup temporary CSVs after loading
                log.info("Cleaning up temporary broadcast CSVs...")
                shutil.rmtree(mdb_csv_dir)

            # Load all existing ABS population data from disk into staging
            abs_pop_dir = settings.source_dir / "abs_population"
            if abs_pop_dir.exists():
                for csv_path in abs_pop_dir.glob("*.csv"):
                    table_name = f"abs_data_{csv_path.stem.lower()}"
                    log.debug(f"Pre-loading {table_name} from disk...")
                    con.execute(f"CREATE OR REPLACE TABLE staging.{table_name} AS SELECT * FROM read_csv_auto('{csv_path}', sample_size=-1, max_line_size=32000002);")

            # Update Metadata if we got new boundaries
            if update_geo:
                con.execute("CREATE OR REPLACE TABLE staging.abs_metadata (key TEXT, value TEXT);")
                con.execute(f"INSERT INTO staging.abs_metadata VALUES ('lga_start_date', '{latest_start_date}');")
                con.execute(f"INSERT INTO staging.abs_metadata VALUES ('asgs_edition', '{edition_year}');")
                
                # Convert new shapefiles to Parquet (adds to existing parquet files in data/geo)
                process_spatial.convert_shapefiles_to_parquet(con)

            # Execute the same sequence of join operations (Steps 1, 2, 4-8) to ensure 
            # downstream tables reflect the latest ACMA/ACNC data against the static Geo data.
            
            log.info("Executing ACMA queries...")
            db.execute_sql_dir(con, "sql/acma")

            log.info("Executing ACNC queries...")
            db.execute_sql_dir(con, "sql/acnc")
            
            # Reload CBF Applications
            load_cbf_applications(con)
            
            # Map devices to Primary SAL/LGA and generate concordance if geo updated
            if update_geo:
                process_spatial.run_generate_concordance(con)
            process_spatial.run_process_devices(con)
            process_spatial.run_calculate_coverage(con)

            log.info("Executing ABS queries...")
            db.execute_sql_dir(con, "sql/abs")
            
            # Final Step: Sync ABS Population Data (if configured)
            abs_api.sync_abs_population_data(con)
            
            # Update Audit Metadata
            db.update_audit_timestamp(con)
            
        log.info("REFRESH pipeline completed successfully.")
        return True
    except Exception as e:
        log.error(f"REFRESH pipeline failed: {e}")
        return False
