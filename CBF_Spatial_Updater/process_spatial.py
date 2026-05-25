#python libraries for table and spatial data processing
import pandas as pd
import geopandas as gpd
import glob
import sys

print("Suburb and LGA matching process started")

#Defining file paths in line with docker setup
devices_file = '/app/data/device_details.csv'
output_file = '/app/data/PowerBI_Device_Mapping.csv'

#Dynamically locate and name the spatial boundary files based off year in filename
print("Locating spatial boundary files")
try:
    #looks for any file matching below pattern
    sal_shapes_file = glob.glob('/app/data/sal_*.parquet')[0]
    lga_shapes_file = glob.glob('/app/data/lga_*.parquet')[0]
    
    print(f"Found SAL file: {sal_shapes_file}")
    print(f"Found LGA file: {lga_shapes_file}")
except IndexError:
    print("CRITICAL ERROR: Could not find lga_*.parquet or sal_*.parquet in the /data folder.")
    sys.exit(1)

#Loading coordinates of the devices and converting from numbers to spatial objects
print("device coordinates loading")
df_devices = pd.read_csv(devices_file)
gdf_devices = gpd.GeoDataFrame(
    df_devices,
    geometry=gpd.points_from_xy(df_devices['longitude'], df_devices['latitude']),
    crs="EPSG:4326" 
)

#Match devices to Suburbs (SAL)
print("Matching devices to their suburbs")
gdf_sal = gpd.read_parquet(sal_shapes_file).to_crs("EPSG:4326")
join_sal = gpd.sjoin(gdf_devices, gdf_sal, how="left", predicate="within")

#Match devices to Local Government Areas (LGA)
print("Matching devices to their local government areas")
gdf_lga = gpd.read_parquet(lga_shapes_file).to_crs("EPSG:4326")
join_lga = gpd.sjoin(gdf_devices, gdf_lga, how="left", predicate="within")

#3 column table generated for power bi mapping, with device id, suburb code and lga code
print("Formatting final table")
final_table = df_devices[['sddid']].copy()
final_table['primarySalCode'] = join_sal['salCode']
final_table['primaryLgaCode'] = join_lga['lgaCode']

#Output saved for next refresh of power bi dataset
final_table.to_csv(output_file, index=False)
print(f"Complete, Mapping file saved to {output_file}")