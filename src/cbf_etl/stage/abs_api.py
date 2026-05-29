"""ABS Data API integration for population data discovery and fetching."""

import logging
import csv
import re
from pathlib import Path
import requests
import yaml
import pandas as pd
from cbf_common.config import settings

log = logging.getLogger(__name__)

ABS_API_BASE = "https://data.api.abs.gov.au/rest"

def update_abs_catalogue():
    """Fetch all available ABS Dataflows and create a searchable CSV catalogue."""
    url = f"{ABS_API_BASE}/dataflow/ABS?detail=allstubs"
    headers = {"Accept": "application/vnd.sdmx.structure+json"}
    
    log.info(f"Fetching ABS Dataflow catalogue from {url}...")
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        # SDMX structure JSON nesting: data -> dataflows
        dataflows = data.get("data", {}).get("dataflows", [])
        output_file = Path("docs/abs_catalogue.csv")
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Name", "Description"])
            
            for df in dataflows:
                df_id = df.get("id")
                name = df.get("name")
                description = df.get("description", "")
                writer.writerow([df_id, name, description])
                
        log.info(f"Successfully updated {output_file} with {len(dataflows)} datasets.")
        return True
    except Exception as e:
        log.error(f"Failed to update ABS catalogue: {e}")
        return False

def get_available_geo_years():
    """Scan data/geo/ for parquet files and extract unique years."""
    years = set()
    if settings.geo_dir.exists():
        for f in settings.geo_dir.glob("*.parquet"):
            match = re.search(r"_(\d{4})\.parquet$", f.name)
            if match:
                years.add(match.group(1))
    return sorted(list(years))

from cbf_etl.stage import fetchers

def sync_abs_population_data(con):
    """Fetch and load population data for selected ABS Dataflows.
    
    Checks years from geo data, but also attempts to fetch surrounding years 
    (up to the current year) to ensure comprehensive coverage.
    """
    config_path = Path("abs_sources.yml")
    if not config_path.exists():
        log.info("No abs_sources.yml found. Skipping ABS population sync.")
        return

    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
            selected_ids = config.get("selected_dataflows", [])
            if not selected_ids:
                log.info("No Dataflows selected in abs_sources.yml.")
                return
    except Exception as e:
        log.error(f"Failed to read {config_path}: {e}")
        return

    geo_years = get_available_geo_years()
    if not geo_years:
        log.warning("No geographical data years detected. Using current year as baseline.")
        geo_years = [str(pd.Timestamp.now().year)]

    # Expand years to include everything from the earliest geo year to the present year
    # to catch updates that might be newer than our boundaries.
    current_year = pd.Timestamp.now().year
    start_year = int(min(geo_years))
    target_years = [str(y) for y in range(start_year, current_year + 1)]
    
    log.info(f"Syncing ABS data for years: {target_years}")

    output_dir = settings.source_dir / "abs_population"
    output_dir.mkdir(parents=True, exist_ok=True)

    for df_item in selected_ids:
        df_id = df_item if isinstance(df_item, str) else df_item.get("id")
        if not df_id:
            continue

        for year in target_years:
            target_file = output_dir / f"{df_id}_{year}.csv"
            table_name = f"staging.abs_data_{df_id.lower()}_{year}"
            
            # format=csvfilewithlabels is the most reliable way to get CSV from ABS API
            url = f"{ABS_API_BASE}/data/{df_id}/all?startPeriod={year}&endPeriod={year}&format=csvfilewithlabels"
            
            try:
                # Pre-check: If file exists, ensure it's not XML
                if target_file.exists():
                    with open(target_file, 'rb') as f:
                        if b"<?xml" in f.read(100):
                            log.warning(f"Purging invalid XML file: {target_file}")
                            target_file.unlink()

                # Use smart fetcher
                success, changed = fetchers.download_file(url, target_file, f"ABS_{df_id}", force=False)
                
                if not success:
                    continue

                # Content safety check
                with open(target_file, 'rb') as f:
                    if b"<?xml" in f.read(100):
                        log.warning(f"ABS API returned XML for {df_id}/{year}. Skipping.")
                        if target_file.exists(): target_file.unlink()
                        continue
                table_exists = con.execute(f"SELECT count(*) FROM information_schema.tables WHERE table_schema = 'staging' AND table_name = 'abs_data_{df_id.lower()}_{year}'").fetchone()[0] > 0
                
                if changed or not table_exists:
                    log.info(f"Loading {table_name} into DuckDB...")
                    # ABS CSVs can have very long lines in their metadata/header sections
                    con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto('{target_file}', sample_size=-1, max_line_size=32000002);")
                else:
                    log.info(f"Table {table_name} is already up to date. Skipping load.")
                
            except Exception as e:
                log.warning(f"Skipping {df_id} for {year} due to unexpected issue: {e}")

    log.info("ABS Population sync complete.")
