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
    """Fetch all available ABS Dataflows and create a searchable CSV catalogue with year metadata."""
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
            writer.writerow(["ID", "Name", "Years", "Description"])
            
            for df in dataflows:
                df_id = df.get("id")
                name = df.get("name")
                description = df.get("description", "")
                
                # Heuristic: Extract year ranges from name/description
                years_found = []
                # Match "YYYY to YYYY" or "YYYY-YY" or "YYYY onwards"
                range_match = re.search(r"\b(20\d{2})\s+to\s+(20\d{2})\b", name + " " + description)
                onwards_match = re.search(r"\b(20\d{2})\s+onwards\b", name + " " + description)
                
                if range_match:
                    start, end = int(range_match.group(1)), int(range_match.group(2))
                    years_found = [str(y) for y in range(start, end + 1)]
                elif onwards_match:
                    start = int(onwards_match.group(1))
                    # Cap at current year + 1 for safety
                    years_found = [str(y) for y in range(start, pd.Timestamp.now().year + 2)]
                else:
                    # Fallback to finding all individual 4-digit years starting with 20
                    matches = re.findall(r"\b(20\d{2})\b", name + " " + description)
                    if matches:
                        years_found = sorted(list(set(matches)))
                
                writer.writerow([df_id, name, ",".join(years_found), description])
                
        log.info(f"Successfully updated {output_file} with {len(dataflows)} datasets.")
        return True
    except Exception as e:
        log.error(f"Failed to update ABS catalogue: {e}")
        return False

def get_abs_dataflow_years(df_id):
    """Attempt to find available years for a dataflow from the catalogue."""
    catalogue_path = Path("docs/abs_catalogue.csv")
    if not catalogue_path.exists():
        return None
        
    try:
        df = pd.read_csv(catalogue_path)
        row = df[df['ID'] == df_id]
        if not row.empty:
            years_str = str(row.iloc[0]['Years'])
            if years_str and years_str != 'nan':
                return years_str.split(',')
    except Exception:
        pass
    return None

def get_geo_years_by_type():
    """Scan data/geo/ for parquet files and extract unique years per boundary type."""
    data = {"lga": [], "sal": []}
    if settings.geo_dir.exists():
        for f in settings.geo_dir.glob("*.parquet"):
            match = re.search(r"(lga|sal)_(\d{4})\.parquet$", f.name.lower())
            if match:
                t, y = match.groups()
                data[t].append(y)
    return {k: sorted(list(set(v))) for k, v in data.items()}

from cbf_etl.stage import fetchers

def sync_abs_population_data(con):
    """Fetch and load population data for selected ABS Dataflows.
    
    Targets years based on available geographical boundaries on file:
    - LGA datasets use years since earliest LGA geo file.
    - SAL datasets use years since earliest SAL geo file.
    - Macro datasets use the union of both.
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

    geo_data = get_geo_years_by_type()
    current_year = pd.Timestamp.now().year
    
    def get_range(years):
        if not years: return []
        return [str(y) for y in range(int(min(years)), current_year + 1)]

    lga_range = get_range(geo_data['lga'])
    sal_range = get_range(geo_data['sal'])
    
    # Macro range covers all years we have any geography for
    all_geo_years = sorted(list(set(geo_data['lga'] + geo_data['sal'])))
    macro_range = get_range(all_geo_years)
    
    if not macro_range:
        log.warning("No geographical data years detected. Using current year as baseline.")
        macro_range = [str(current_year)]
        lga_range, sal_range = macro_range, macro_range

    output_dir = settings.source_dir / "abs_population"
    output_dir.mkdir(parents=True, exist_ok=True)

    for df_item in selected_ids:
        df_id = df_item if isinstance(df_item, str) else df_item.get("id")
        if not df_id:
            continue
            
        # Determine target geo range based on dataset type
        if "LGA" in df_id:
            geo_range = lga_range
            type_label = "LGA"
        elif "SAL" in df_id:
            geo_range = sal_range
            type_label = "SAL"
        else:
            geo_range = macro_range
            type_label = "Macro"

        # Cross-reference with available years in catalogue
        available_years = get_abs_dataflow_years(df_id)
        
        if df_id.startswith("C21_") or "SEIFA" in df_id:
            # Baseline data needed by SQL scripts regardless of current geo vintage
            target_years = ["2021"]
            if "2021" not in geo_range:
                log.info(f"Including 2021 baseline for {df_id} despite {type_label} geo range {min(geo_range, default='?')}-{max(geo_range, default='?')}")
        elif available_years:
            target_years = [y for y in geo_range if y in available_years]
            # Fallback for annual series that might have newer data than catalogue
            if not target_years and any(kw in df_id for kw in ["ANNUAL", "CPI", "ANA_EXP"]):
                target_years = [y for y in geo_range if int(y) >= int(min(available_years, default=0))]
        else:
            target_years = geo_range
            
        if not target_years:
            log.info(f"Skipping {df_id}: No overlapping years found for {type_label} geo range.")
            continue

        log.info(f"Syncing ABS {df_id} for years: {target_years}")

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
                success, changed = fetchers.download_file(
                    url, 
                    target_file, 
                    f"ABS_{df_id}", 
                    force=False,
                    accept_header="text/csv"
                )
                
                if not success:
                    # If it's a 404 for a specific year, it might just not be available yet.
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
