"""Spatial processing for the ETL pipeline."""

import logging
import glob
from pathlib import Path
import geopandas as gpd
import pandas as pd
import re
from cbf_common.config import settings

log = logging.getLogger(__name__)

def convert_shapefiles_to_parquet(con):
    """Find unzipped ABS boundary files and convert them to optimized GeoParquet."""
    log.info("Converting raw ABS boundaries to GeoParquet format...")
    
    settings.geo_dir.mkdir(parents=True, exist_ok=True)
    
    lga_start_date = "2021-07-01"
    asgs_edition = "3"
    
    for struct in ["lga", "sal"]:
        extract_dir = settings.source_dir / "abs_geo_raw" / f"{struct}_extract"
        if not extract_dir.exists():
            log.warning(f"No extraction directory found for {struct.upper()}.")
            continue
            
        # Find the first .shp or .gpkg file
        spatial_files = list(extract_dir.glob("**/*.shp")) + list(extract_dir.glob("**/*.gpkg"))
        if not spatial_files:
            log.warning(f"No .shp or .gpkg files found in {extract_dir}.")
            continue
            
        source_file = spatial_files[0]
        log.info(f"Loading {source_file} with GeoPandas...")
        
        # Read the file
        gdf = gpd.read_file(source_file)
        
        # Standardize column names (e.g. LGA_CODE25 -> lga_code)
        rename_map = {}
        for col in gdf.columns:
            col_lower = col.lower()
            if col_lower.startswith(f"{struct}_code"):
                rename_map[col] = f"{struct}_code"
            elif col_lower.startswith(f"{struct}_name"):
                rename_map[col] = f"{struct}_name"
            elif col_lower.startswith("ste_name"):
                rename_map[col] = "state"
            elif col_lower.startswith("areasqkm"):
                rename_map[col] = "area_sqkm"
        
        gdf.rename(columns=rename_map, inplace=True)
        
        # We need to extract the year from the filename to name the parquet correctly
        # e.g., LGA_2025_AUST_GDA2020.shp -> 2025
        year = "2021"
        match = re.search(rf"{struct}_(\d{{4}})", source_file.name.lower())
        if match:
            year = match.group(1)
            
        if struct == "lga":
            lga_start_date = f"{year}-07-01"
            
        output_parquet = settings.geo_dir / f"{struct}_{year}.parquet"
        log.info(f"Writing GeoParquet to {output_parquet}...")
        gdf.to_parquet(output_parquet)
        
    # Inject metadata into DuckDB so the SQL conform layer has it available
    con.execute("CREATE OR REPLACE TABLE staging.abs_metadata (key TEXT, value TEXT);")
    con.execute(f"INSERT INTO staging.abs_metadata VALUES ('lga_start_date', '{lga_start_date}');")
    con.execute(f"INSERT INTO staging.abs_metadata VALUES ('asgs_edition', '{asgs_edition}');")

def get_latest_parquet(prefix: str) -> Path:
    """Find the latest parquet file matching a prefix in the geo dir."""
    files = list(settings.geo_dir.glob(f"{prefix}_*.parquet"))
    if not files:
        raise FileNotFoundError(f"Could not find {prefix}_*.parquet in {settings.geo_dir}")
    # Sort to get the latest (e.g. lga_2025 > lga_2024)
    return sorted(files)[-1]

def run_generate_concordance(con):
    """Generate SAL to LGA concordance table and load into DuckDB."""
    log.info("Generating SAL to LGA Concordance")

    con.execute("CREATE SCHEMA IF NOT EXISTS conform;")

    try:
        sal_shapes_file = get_latest_parquet("sal")
        lga_shapes_file = get_latest_parquet("lga")
    except FileNotFoundError as e:
        log.error(e)
        return

    # --- Build Core Dimension Tables ---
    log.info("Building ABSSuburb and LGARegion dimension tables in DuckDB...")
    
    # Retrieve metadata
    res = con.execute("SELECT value FROM staging.abs_metadata WHERE key = 'lga_start_date' LIMIT 1").fetchone()
    lga_start_date = f"'{res[0]}'" if res else "'2021-07-01'"
    res_ed = con.execute("SELECT value FROM staging.abs_metadata WHERE key = 'asgs_edition' LIMIT 1").fetchone()
    asgs_edition = f"'{res_ed[0]}'" if res_ed else "'3'"

    con.execute(f"""
        CREATE OR REPLACE TABLE conform.abs_suburb AS
        SELECT DISTINCT
            sal_code,
            sal_name,
            {asgs_edition} AS asgs_edition,
            state,
            area_sqkm,
            false AS is_remainder,
            geometry AS geom
        FROM read_parquet('{sal_shapes_file}')
    """)
    
    con.execute(f"""
        CREATE OR REPLACE TABLE conform.lga_region AS
        SELECT DISTINCT
            lga_code,
            lga_name,
            CAST({lga_start_date} AS DATE) AS lga_start_date,
            state,
            area_sqkm,
            geometry AS geom
        FROM read_parquet('{lga_shapes_file}')
    """)
    # --- End Core Dimension Tables ---

    log.info("Loading maps and projecting for area calculation (EPSG:3577)")
    gdf_sal = gpd.read_parquet(sal_shapes_file).to_crs("EPSG:3577")
    gdf_lga = gpd.read_parquet(lga_shapes_file).to_crs("EPSG:3577")

    gdf_sal['original_sal_area'] = gdf_sal.geometry.area

    log.info("Running spatial intersection (might take a few minutes)")
    intersected_gdf = gpd.overlay(gdf_sal, gdf_lga, how='intersection')

    intersected_gdf['intersected_area'] = intersected_gdf.geometry.area
    intersected_gdf['area_weight_pct_raw'] = intersected_gdf['intersected_area'] / intersected_gdf['original_sal_area']
    intersected_gdf['area_weight_pct_applied'] = intersected_gdf['area_weight_pct_raw'].round(4)

    # Removal of small overlaps
    intersected_gdf = intersected_gdf[intersected_gdf['area_weight_pct_applied'] > 0.001]

    # Map ABS columns correctly
    # Depending on ASGS edition, columns might be SAL_CODE21 or similar
    # We find the column that has 'sal_code' in its name (case insensitive)
    sal_col = next((c for c in intersected_gdf.columns if 'sal_code' in c.lower()), None)
    lga_col = next((c for c in intersected_gdf.columns if 'lga_code' in c.lower()), None)
    
    if not sal_col or not lga_col:
        log.warning("Could not identify SAL or LGA code columns in GeoParquet. Concordance failed.")
        return

    final_concordance = intersected_gdf[[sal_col, lga_col, 'area_weight_pct_raw', 'area_weight_pct_applied']].copy()
    final_concordance.rename(columns={sal_col: 'sal_code', lga_col: 'lga_code'}, inplace=True)

    log.info("Loading concordance into DuckDB conform schema...")
    con.execute("CREATE OR REPLACE TABLE conform.sal_lga_concordance AS SELECT * FROM final_concordance")
    log.info("Concordance generation complete.")

def run_process_devices(con):
    """Assign Primary SAL and LGA to devices based on coordinate."""
    log.info("Matching devices to Suburbs and LGAs")

    try:
        sal_shapes_file = get_latest_parquet("sal")
        lga_shapes_file = get_latest_parquet("lga")
    except FileNotFoundError as e:
        log.error(e)
        return

    # Extract device coordinates from DuckDB
    # We only care about devices that have a site (and therefore a coordinate)
    df_devices = con.execute("""
        SELECT device_id, latitude, longitude 
        FROM conform.dim_transmitter t
        JOIN conform.dim_site s ON t.site_id = s.site_id
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
    """).df()
    
    # Normalize column names to lowercase to prevent KeyErrors from source CSV case variations
    df_devices.columns = [c.lower() for c in df_devices.columns]

    if df_devices.empty:
        log.info("No sited devices found to map.")
        return

    gdf_devices = gpd.GeoDataFrame(
        df_devices,
        geometry=gpd.points_from_xy(df_devices['longitude'], df_devices['latitude']),
        crs="EPSG:4326" 
    )

    log.info("Loading map boundaries...")
    gdf_sal = gpd.read_parquet(sal_shapes_file).to_crs("EPSG:4326")
    gdf_lga = gpd.read_parquet(lga_shapes_file).to_crs("EPSG:4326")

    log.info("Performing point-in-polygon joins...")
    join_sal = gpd.sjoin(gdf_devices, gdf_sal, how="left", predicate="within")
    join_lga = gpd.sjoin(gdf_devices, gdf_lga, how="left", predicate="within")

    sal_col = next((c for c in gdf_sal.columns if 'sal_code' in c.lower()), None)
    lga_col = next((c for c in gdf_lga.columns if 'lga_code' in c.lower()), None)

    final_table = pd.DataFrame({
        'device_id': df_devices['device_id'],
        'primary_sal_code': join_sal[sal_col] if sal_col else None,
        'primary_lga_code': join_lga[lga_col] if lga_col else None
    })

    log.info("Updating conform.dim_transmitter with primary codes...")
    # Load the mapping back into DuckDB as a temp table, then update dim_transmitter
    con.execute("CREATE OR REPLACE TEMP TABLE temp_device_mapping AS SELECT * FROM final_table;")
    
    con.execute("ALTER TABLE conform.dim_transmitter ADD COLUMN IF NOT EXISTS primary_sal_code TEXT;")
    con.execute("ALTER TABLE conform.dim_transmitter ADD COLUMN IF NOT EXISTS primary_lga_code BIGINT;")
    
    con.execute("""
        UPDATE conform.dim_transmitter t
        SET primary_sal_code = m.primary_sal_code,
            primary_lga_code = m.primary_lga_code
        FROM temp_device_mapping m
        WHERE t.device_id = m.device_id;
    """)
    log.info("Device mapping complete.")

def run_calculate_coverage(con):
    """Calculate high-precision spatial coverage (radial reach) for devices."""
    log.info("Calculating high-precision device coverage (reach)...")

    # Ensure tables exist even if we return early (prevent Catalog Errors)
    con.execute("CREATE SCHEMA IF NOT EXISTS conform;")
    con.execute("CREATE TABLE IF NOT EXISTS conform.est_abs_suburbs_in_range (sdd_id BIGINT, sal_code TEXT, area_coverage_pct DOUBLE);")
    con.execute("CREATE TABLE IF NOT EXISTS conform.est_lga_in_range (sdd_id BIGINT, lga_code BIGINT, area_coverage_pct DOUBLE);")
    
    # Debug: Check if they actually exist in the catalog
    tables = con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'conform'").fetchall()
    log.info(f"Verified tables in conform schema: {tables}")

    try:
        # Check if dim_transmitter exists and has columns
        cols = con.execute("DESCRIBE conform.dim_transmitter").fetchall()
        log.info(f"dim_transmitter columns: {[c[0] for c in cols]}")
    except Exception as e:
        log.error(f"Debug check failed: {e}")

    try:
        sal_shapes_file = get_latest_parquet("sal")
        lga_shapes_file = get_latest_parquet("lga")
    except FileNotFoundError as e:
        log.error(f"Coverage calculation skipped: {e}")
        return

    # 1. Fetch active devices from DuckDB
    df_active = con.execute("""
        SELECT 
            t.device_id as sdd_id, 
            s.latitude, 
            s.longitude, 
            t.estimated_range_km
        FROM conform.dim_transmitter t
        JOIN conform.dim_site s ON t.site_id = s.site_id
        WHERE t.estimated_range_km IS NOT NULL 
          AND t.estimated_range_km > 0
          AND s.latitude IS NOT NULL 
          AND s.longitude IS NOT NULL
    """).df()

    if df_active.empty:
        log.info("No active devices with estimated range found.")
        return

    # 2. Convert to GeoDataFrame and project to Australian Albers (EPSG:3577) for accurate area
    log.info(f"Projecting {len(df_active)} devices for radial buffering...")
    gdf_points = gpd.GeoDataFrame(
        df_active,
        geometry=gpd.points_from_xy(df_active['longitude'], df_active['latitude']),
        crs="EPSG:4326"
    ).to_crs("EPSG:3577")

    # 3. Buffer by estimated_range_km (converted to meters)
    gdf_points['geometry'] = gdf_points.buffer(gdf_points['estimated_range_km'] * 1000)

    # 4. Load boundaries and project
    log.info("Loading map boundaries for intersection...")
    gdf_sal = gpd.read_parquet(sal_shapes_file).to_crs("EPSG:3577")
    gdf_lga = gpd.read_parquet(lga_shapes_file).to_crs("EPSG:3577")
    
    # Pre-calculate areas for coverage percentage
    gdf_sal['sal_total_area'] = gdf_sal.geometry.area
    gdf_lga['lga_total_area'] = gdf_lga.geometry.area

    # 5. Run Intersections
    log.info("Calculating SAL intersections...")
    sal_overlap = gpd.overlay(gdf_points, gdf_sal, how="intersection")
    sal_overlap['area_coverage_pct'] = sal_overlap.geometry.area / sal_overlap['sal_total_area']
    
    log.info("Calculating LGA intersections...")
    lga_overlap = gpd.overlay(gdf_points, gdf_lga, how="intersection")
    lga_overlap['area_coverage_pct'] = lga_overlap.geometry.area / lga_overlap['lga_total_area']

    # 6. Format and export to DuckDB
    # Extract code columns - handle potential naming variations
    sal_code_col = next((c for c in sal_overlap.columns if 'sal_code' in c.lower()), 'sal_code')
    lga_code_col = next((c for c in lga_overlap.columns if 'lga_code' in c.lower()), 'lga_code')

    res_sal = sal_overlap[['sdd_id', sal_code_col, 'area_coverage_pct']].rename(columns={sal_code_col: 'sal_code'})
    res_lga = lga_overlap[['sdd_id', lga_code_col, 'area_coverage_pct']].rename(columns={lga_code_col: 'lga_code'})

    log.info("Updating conform.est_abs_suburbs_in_range and conform.est_lga_in_range...")
    con.execute("CREATE OR REPLACE TABLE conform.est_abs_suburbs_in_range AS SELECT * FROM res_sal")
    con.execute("CREATE OR REPLACE TABLE conform.est_lga_in_range AS SELECT * FROM res_lga")
    
    log.info("Coverage calculation complete.")
