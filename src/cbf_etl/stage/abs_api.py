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

def sync_abs_population_data(con):
    """Fetch and load population data for selected ABS Dataflows and available years."""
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

    years = get_available_geo_years()
    if not years:
        log.warning("No geographical data years detected in data/geo/. Cannot match population data.")
        return

    output_dir = settings.source_dir / "abs_population"
    output_dir.mkdir(parents=True, exist_ok=True)

    for df_item in selected_ids:
        df_id = df_item if isinstance(df_item, str) else df_item.get("id")
        if not df_id:
            continue

        for year in years:
            target_file = output_dir / f"{df_id}_{year}.csv"
            
            # API URL for CSV data
            # Simplified format: rest/data/dataflowID/all?startPeriod=YYYY&endPeriod=YYYY
            url = f"{ABS_API_BASE}/data/{df_id}/all?startPeriod={year}&endPeriod={year}"
            headers = {"Accept": "text/csv"}
            
            log.info(f"Syncing ABS data: {df_id} for year {year} from {url}...")
            try:
                response = requests.get(url, headers=headers, timeout=60)
                
                # ABS API returns 404 or 400 if the dataflow doesn't support the requested year/period
                if response.status_code in [400, 404]:
                    log.warning(f"ABS data {df_id} is not available for year {year} (API returned {response.status_code}). Skipping.")
                    continue
                    
                response.raise_for_status()
                
                with open(target_file, "wb") as f:
                    f.write(response.content)
                
                # Load into DuckDB staging
                table_name = f"staging.abs_data_{df_id.lower()}_{year}"
                con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto('{target_file}', sample_size=-1);")
                log.info(f"Successfully loaded {table_name}")
                
            except Exception as e:
                log.warning(f"Skipping {df_id} for {year} due to unexpected issue: {e}")

    log.info("ABS Population sync complete.")
