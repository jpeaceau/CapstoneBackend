import pandas as pd
import geopandas as gpd
import glob
import sys

print("Effective range calculation")

#file path search
devices_file = '/app/data/device_details.csv'
sites_file = '/app/data/site.csv'

try:
    sal_file = glob.glob('/app/data/sal_*.parquet')[0]
    lga_file = glob.glob('/app/data/lga_*.parquet')[0]
except IndexError:
    print("Error: Could not find map files (SAL/LGA) in the /app/data/ folder.")
    sys.exit(1)

#Loading CSV data
print("Datasets loading")
try:
    df_devices = pd.read_csv(devices_file)
    df_sites = pd.read_csv(sites_file)
except FileNotFoundError as e:
    print(f"Error: Missing expected CSV input file. {e}")
    sys.exit(1)

#Database join / merge to combine device details with site coordinates
print("Merging site coordinates with device details")
if 'siteId' not in df_devices.columns or 'siteId' not in df_sites.columns:
    print("Error: 'siteId' column missing from one or both files. check column titles")
    sys.exit(1)

df_merged = pd.merge(df_devices, df_sites, on='siteId', how='inner')

#Active signal search
print("Filtering for active signal ranges")
if 'estimatedEffectRangeKm' not in df_merged.columns:
    print("Error: 'estimatedEffectRangeKm' column not found in merged dataset")
    sys.exit(1)

df_active = df_merged[df_merged['estimatedEffectRangeKm'].notna() & (df_merged['estimatedEffectRangeKm'] > 0)]

if df_active.empty:
    print("No active devices found with an estimated effect range")
    sys.exit(0)

#Converting to EPSG:4326
print("Spatial coordinates check")
try:
    gdf_points = gpd.GeoDataFrame(
        df_active,
        geometry=gpd.points_from_xy(df_active['longitude'], df_active['latitude']),
        crs="EPSG:4326"
    )
except KeyError:
    print("Error: 'longitude' or 'latitude' columns missing from the Site file")
    sys.exit(1)

#Meter calculation via EPSG:3577 projection
print("meterage calculation projection")
gdf_flat_points = gdf_points.to_crs("EPSG:3577")
gdf_sal = gpd.read_parquet(sal_file).to_crs("EPSG:3577")
gdf_lga = gpd.read_parquet(lga_file).to_crs("EPSG:3577")

#Radial buffer calculations
print("Radial coverage generation")
gdf_flat_points['geometry'] = gdf_flat_points.buffer(gdf_flat_points['estimatedEffectRangeKm'] * 1000)

#Finding overlapping / intersecting points
print("Calculating Suburb (SAL) intersections")
sal_overlap = gpd.sjoin(gdf_flat_points, gdf_sal, how="inner", predicate="intersects")

print("Calculating LGA signal intersections")
lga_overlap = gpd.sjoin(gdf_flat_points, gdf_lga, how="inner", predicate="intersects")

#Relationship formatting for bridge tables
print("prepping database export tables")
try:
    device_sal_range = sal_overlap[['sddId', 'salCode']].drop_duplicates()
    device_lga_range = lga_overlap[['sddId', 'lgaCode']].drop_duplicates()
except KeyError:
    print("Error: 'sddId', 'salCode', or 'lgaCode' - column naming mismatch")
    sys.exit(1)

#Export files
device_sal_range.to_csv('/app/data/DeviceSalRange.csv', index=False)
device_lga_range.to_csv('/app/data/DeviceLgaRange.csv', index=False)

print("Files exported")