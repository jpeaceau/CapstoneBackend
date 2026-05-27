import pandas as pd
import geopandas as gpd
import glob
import sys

print("Generating SAL to LGA Concordance")

#Locate spatial boundary files
try:
    sal_shapes_file = glob.glob('/app/data/sal_*.parquet')[0]
    lga_shapes_file = glob.glob('/app/data/lga_*.parquet')[0]
except IndexError:
    print("Error: Could not find map files in the /data folder.")
    sys.exit(1)

#Using (EPSG:3577) for accurate square meterage calculations
print("Loading maps and projecting for area calculation")
gdf_sal = gpd.read_parquet(sal_shapes_file).to_crs("EPSG:3577")
gdf_lga = gpd.read_parquet(lga_shapes_file).to_crs("EPSG:3577")

#Calculating Original Suburb Area for later percentage calculations
gdf_sal['original_sal_area'] = gdf_sal.geometry.area

#Running Spatial Calculation
print("Running spatial calculation (might take a few minutes)")
intersected_gdf = gpd.overlay(gdf_sal, gdf_lga, how='intersection')

#Calculating new area
intersected_gdf['intersected_area'] = intersected_gdf.geometry.area

#Calculating coverage percentages
intersected_gdf['areaWeightPctRaw'] = intersected_gdf['intersected_area'] / intersected_gdf['original_sal_area']

#Calculating average percentage and rounding to ensure highest data accuracy
intersected_gdf['areaWeightPctApplied'] = intersected_gdf['areaWeightPctRaw'].round(4)

#Removal of small overlaps
intersected_gdf = intersected_gdf[intersected_gdf['areaWeightPctApplied'] > 0.001]

#Formatting and exporting to CSV
print("Formatting final Concordance table...")
final_concordance = intersected_gdf[['salCode', 'lgaCode', 'areaWeightPctRaw', 'areaWeightPctApplied']]

output_file = '/app/data/abs_sal_lga_concordance.csv'
final_concordance.to_csv(output_file, index=False)
print(f"Calculations complete, file saved too: {output_file}")