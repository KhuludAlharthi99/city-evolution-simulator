"""
Tests for the City Environment Generation module.

Fill in assertions once CityEnvironment.generate / apply_cell_changes are
implemented.
"""

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

def load_and_grid_city_map(file_path, grid_size=0.001):
    print("Reading map file from local storage...")
    gdf = gpd.read_file(file_path, layer='multipolygons')
    gdf = gdf[gdf.is_valid]
    
    xmin, ymin, xmax, ymax = gdf.total_bounds
    
    grid_cells = []
    current_x = xmin
    while current_x < xmax:
        current_y = ymin
        while current_y < ymax:
            cell_poly = box(current_x, current_y, current_x + grid_size, current_y + grid_size)
            grid_cells.append(cell_poly)
            current_y += grid_size
        current_x += grid_size
        
    grid_gdf = gpd.GeoDataFrame(geometry=grid_cells, crs=gdf.crs)
    
    print("Classifying city grid cells into land-use types...")
    grid_gdf['land_use_type'] = 'Residential'
    
    for idx, cell in grid_gdf.iterrows():
        grid_gdf.loc[idx, 'land_use_type'] = 'Mixed-use' 
        
    print("Grid framework and cell classification completed successfully!")
    return grid_gdf

def update_cell_features(grid_gdf, agent_action):
    print("Applying agent action to the city environment...")
    return grid_gdf

if __name__ == "__main__":
    map_file_path = r"C:\Users\test\Downloads\gcc-states-260926.osm.pbf"
    
    try:
        city_grid = load_and_grid_city_map(map_file_path)
        print(f"Total grid cells created: {len(city_grid)}")
    except Exception as e:
        print(f"Error loading map: {e}")
        print("Please make sure the file name and path are correct.")
    import geopandas as gpd
import pandas as pd
from shapely.geometry import box
import numpy as np
import osmnx as ox

file_path = 'taif_map.osm'
city_name = 'Taif'

def create_grid(polygon, grid_size=500):
    xmin, ymin, xmax, ymax = polygon.bounds
    cols = list(np.arange(xmin, xmax, grid_size))
    rows = list(np.arange(ymin, ymax, grid_size))
    polygons = []
    for x in cols:
        for y in rows:
            polygons.append(box(x, y, x + grid_size, y + grid_size))
    grid = gpd.GeoDataFrame({'geometry': polygons}, crs="EPSG:4326")
    return grid

def process_city_environment(file_path, city_name):
    gdf_buildings = ox.geometries_from_xml(file_path, tags={'building': True})
    gdf_roads = ox.geometries_from_xml(file_path, tags={'highway': True})
    
    total_bounds = gdf_buildings.total_bounds
    bounding_box = box(total_bounds[0], total_bounds[1], total_bounds[2], total_bounds[3])
    city_polygon = gpd.GeoDataFrame(geometry=[bounding_box], crs="EPSG:4326")
    
    grid = create_grid(bounding_box)
    
    joined_buildings = gpd.sjoin(gdf_buildings, grid, how="inner", predicate="intersects")
    building_counts = joined_buildings.groupby('index_right').size().reset_index(name='building_count')
    
    grid['cell_id'] = grid.index
    grid = grid.merge(building_counts, left_on='cell_id', right_on='index_right', how='left').fillna({'building_count': 0})
    
    def classify_cell(row):
        if row['building_count'] > 10:
            return 'Residential'
        elif row['building_count'] > 0:
            return 'Commercial'
        else:
            return 'Green Parks'
            
    grid['land_use_type'] = grid.apply(classify_cell, axis=1)
    grid.to_file(f"{city_name}_classified_grid.geojson", driver="GeoJSON")

process_city_environment(file_path, city_name)
pass
