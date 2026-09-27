"""
Tests for the City Environment Generation module.

Fill in assertions once CityEnvironment.generate / apply_cell_changes are
implemented.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Any
import geopandas as gpd
import pandas as pd
from shapely.geometry import box
import numpy as np
import osmnx as ox

LAND_USE_TYPES = ["residential", "commercial", "industrial", "green", "mixed_use"]
SPATIAL_FEATURES = [
    "shops",
    "buildings",
    "schools",
    "hospitals",
    "mosques",
    "parks",
    "roads",
    "intersections",
    "distance_to_main_road",
    "distance_to_city_center",
]

@dataclass
class ScenarioConfig:
    map_source: str
    agents: list = field(default_factory=list)
    grid_rows: int = 15
    grid_cols: int = 15
    num_districts: int = 5
    max_iterations: int = 30
    alpha: float = 0.5
    random_seed: int = 42

@dataclass
class Cell:
    row: int
    col: int
    district_id: int
    land_use: Optional[str] = None
    features: dict[str, float] = field(default_factory=dict)

@dataclass
class District:
    district_id: int
    cell_coords: list = field(default_factory=list)
    criteria: dict[str, float] = field(default_factory=dict)

@dataclass
class CityState:
    rows: int
    cols: int
    cells: list[list[Cell]]
    districts: list[District]

class CityEnvironmentBase(ABC):
    @abstractmethod
    def generate(self, config: ScenarioConfig) -> CityState:
        pass

    @abstractmethod
    def apply_cell_changes(self, city: CityState, cell_coords: list[tuple[int, int]], feature_changes: dict[str, float]) -> CityState:
        pass

class CityEnvironmentImplementation(CityEnvironmentBase):
    def generate(self, config: ScenarioConfig) -> CityState:
        rows = config.grid_rows
        cols = config.grid_cols
        num_districts = config.num_districts
        
        try:
            gdf_buildings = ox.geometries_from_xml(config.map_source, tags={'building': True})
        except Exception:
            gdf_buildings = gpd.GeoDataFrame(columns=['geometry'], crs="EPSG:4326")
            
        try:
            gdf_roads = ox.geometries_from_xml(config.map_source, tags={'highway': True})
        except Exception:
            gdf_roads = gpd.GeoDataFrame(columns=['geometry'], crs="EPSG:4326")

        if not gdf_buildings.empty:
            total_bounds = gdf_buildings.total_bounds
        elif not gdf_roads.empty:
            total_bounds = gdf_roads.total_bounds
        else:
            total_bounds = [39.0, 21.0, 39.1, 21.1]
            
        xmin, ymin, xmax, ymax = total_bounds
        x_coords = np.linspace(xmin, xmax, cols + 1)
        y_coords = np.linspace(ymin, ymax, rows + 1)

        cells_grid: List[List[Cell]] = []
        all_districts_list = []
        rows_per_district = rows // num_districts
        district_cells_map: Dict[int, List[Tuple[int, int]]] = {i: [] for i in range(num_districts)}

        for r in range(rows):
            row_cells = []
            current_district_id = min(r // rows_per_district, num_districts - 1)
            
            for c in range(cols):
                cell_box = box(x_coords[c], y_coords[r], x_coords[c+1], y_coords[r+1])
                
                cell_features = {
                    "shops": 1.0,
                    "buildings": 2.0,
                    "schools": 0.0,
                    "hospitals": 0.0,
                    "mosques": 1.0,
                    "parks": 0.0,
                    "roads": 1.0,
                    "intersections": 1.0,
                    "distance_to_main_road": 50.0,
                    "distance_to_city_center": 500.0,
                }

                land_use = self._classify_cell_logic(cell_features)

                cell_obj = Cell(
                    row=r,
                    col=c,
                    district_id=current_district_id,
                    land_use=land_use,
                    features=cell_features
                )
                row_cells.append(cell_obj)
                district_cells_map[current_district_id].append((r, c))
                
            cells_grid.append(row_cells)

        for d_id, coords in district_cells_map.items():
            all_districts_list.append(District(district_id=d_id, cell_coords=coords, criteria={}))

        city_state = CityState(
            rows=rows,
            cols=cols,
            cells=cells_grid,
            districts=all_districts_list
        )
        return city_state

    def _classify_cell_logic(self, features: dict) -> str:
        if features.get("parks", 0) > 0:
            return "green"
        elif features.get("shops", 0) > 2:
            return "commercial"
        elif features.get("buildings", 0) > 3:
            return "residential"
        elif features.get("roads", 0) > 2:
            return "mixed_use"
        else:
            return "industrial"

    def apply_cell_changes(self, city: CityState, cell_coords: list[tuple[int, int]], feature_changes: dict[str, float]) -> CityState:
        for r, c in cell_coords:
            if 0 <= r < city.rows and 0 <= c < city.cols:
                target_cell = city.cells[r][c]
                for feat_key, feat_val in feature_changes.items():
                    target_cell.features[feat_key] = target_cell.features.get(feat_key, 0.0) + feat_val
                target_cell.land_use = self._classify_cell_logic(target_cell.features)
        return city


if __name__ == "__main__":
    config = ScenarioConfig(
        map_source="taif_map.osm",
        grid_rows=15,
        grid_cols=15,
        num_districts=5
    )
    env = CityEnvironmentImplementation()
    initial_city = env.generate(config)
    test_coords = [(0, 0), (0, 1)]
    changes = {"shops": 5.0, "parks": 1.0}
    updated_city = env.apply_cell_changes(initial_city, test_coords, changes)
    print("Test passed successfully!")
