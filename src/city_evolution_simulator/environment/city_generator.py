"""
City Environment Generation module.

Responsibilities:
- load OSM data
- build the simulator grid
- partition the grid into districts
- store raw urban features required by Agent Behavior
- classify cell land use using the FD method
- translate Action Bank action names into raw feature changes
- reclassify after actions
- render the current city state

Land-use classes:
    residential, commercial, industrial, green, mixed_use, no_data

Public/service and transport features remain available for E/P/A/L/S,
but they do not compete for the land-use label.
"""

import os
import numpy as np
import geopandas as gpd
import osmnx as ox
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import xml.etree.ElementTree as ET

from shapely.geometry import box
from shapely.ops import unary_union

from city_evolution_simulator.interfaces import (
    CityEnvironmentBase,
    CityState,
    ScenarioConfig,
    Cell,
    District,
)

from .land_use_classifier import LandUseClassifier


class CityEnvironment(CityEnvironmentBase):

    MAIN_ROADS = {
        "motorway",
        "trunk",
        "primary",
        "secondary",
    }


    # Agents may send only the action name + target cells.
    # The Environment owns the mapping to real urban features.
    ACTION_EFFECTS = {

        "Add Shop": {
            "shops": 1.0,
        },

        "Build Commercial Center": {
           "commercial_buildings": 1.0,
          # "commercial_amenities": 1.0,
        },

        "Remove Shop": {
            "shops": -1.0,
        },

        "Add Residential Building": {
            "residential_buildings": 1.0,
        },

        "Remove Residential Building": {
            "residential_buildings": -1.0,
        },

        "Build Industrial Zone": {
             "industrial_units": 1.0,
            # "roads": 1.0,
        },

        "Remove Industrial Unit": {
            "industrial_units": -1.0,
        },

        "Add School": {
            "schools": 1.0,
        },

        "Add Hospital": {
            "hospitals": 1.0,
        },

        "Remove School": {
            "schools": -1.0,
        },

        "Remove Hospital": {
            "hospitals": -1.0,
        },

        "Add Public Transport Hub": {
            "transport_hubs": 1.0,
        },

        "Expand Road Access": {
            "roads": 1.0,
        },

        "Remove Road Access": {
            "roads": -1.0,
        },

        "Develop Urban Park": {
            "parks": 1.0,
        },

        "Create Green Corridor": {
            "green_corridors": 1.0,
        },

        "Remove Green Area": {
            "_remove_green_feature": 1.0,
        },
    }


    def __init__(self):
        self.classifier = LandUseClassifier()

        self.grid_gdf = None
        self.osm_gdf = None


    # =====================================================
    # GENERATE INITIAL CITY
    # =====================================================

    def generate(
        self,
        config: ScenarioConfig,
    ) -> CityState:

        tags = {
            "building": True,
            "landuse": True,
            "amenity": True,
            "shop": True,
            "leisure": True,
            "highway": True,
            "office": True,
            "religion": True,
            "public_transport": True,
            "railway": True,
            "natural": True,
        }

        osm = ox.features_from_xml(
            config.map_source,
            tags=tags,
        )

        print("OSM total_bounds:", osm.total_bounds)

        if osm.empty:
            raise ValueError(
                "No usable OSM data."
            )


        # -------------------------------------------------
        # Create grid
        # -------------------------------------------------

    

        tree = ET.parse(
           config.map_source)

        root = tree.getroot()

        bounds = root.find("bounds")

        if bounds is None:
            raise ValueError(
               "OSM file does not contain map bounds.")

        minx = float(
           bounds.attrib["minlon"])

        miny = float(
           bounds.attrib["minlat"])

        maxx = float(
           bounds.attrib["maxlon"])

        maxy = float(
           bounds.attrib["maxlat"])


        xs = np.linspace(
            minx,
            maxx,
            config.grid_cols + 1,
        )

        ys = np.linspace(
            miny,
            maxy,
            config.grid_rows + 1,
        )

        grid = gpd.GeoDataFrame(
            [
                {
                    "row": r,
                    "col": c,
                    "geometry": box(
                        xs[c],
                        ys[r],
                        xs[c + 1],
                        ys[r + 1],
                    ),
                }

                for r in range(
                    config.grid_rows
                )
                for c in range(
                    config.grid_cols
                )
            ],
            crs=osm.crs,
        )


        # -------------------------------------------------
        # Project to metric CRS
        # -------------------------------------------------

        crs = grid.estimate_utm_crs()

        grid = grid.to_crs(
            crs
        )

        osm = osm.to_crs(
            crs
        )

        self.grid_gdf = grid.copy()
        self.osm_gdf = osm.copy()


        # -------------------------------------------------
        # District centers
        # -------------------------------------------------

        rng = np.random.default_rng(
            config.random_seed
        )

        all_cells = [
            (r, c)
            for r in range(
                config.grid_rows
            )
            for c in range(
                config.grid_cols
            )
        ]

        chosen = rng.choice(
            len(all_cells),
            config.num_districts,
            replace=False,
        )

        district_centers = [
            all_cells[i]
            for i in chosen
        ]


        # -------------------------------------------------
        # City center + main roads
        # -------------------------------------------------

        city_center = (
            grid.geometry
            .union_all()
            .centroid
        )

        main_roads = []

        if "highway" in osm.columns:

            for _, feature in osm.iterrows():

                highway = self._tag(
                    feature.get(
                        "highway"
                    )
                )

                if highway in self.MAIN_ROADS:

                    main_roads.append(
                        feature.geometry
                    )

        main_roads = (
            unary_union(
                main_roads
            )
            if main_roads
            else None
        )


        # -------------------------------------------------
        # Build cells + raw features
        # -------------------------------------------------

        cells = []

        for r in range(
            config.grid_rows
        ):

            row_cells = []

            for c in range(
                config.grid_cols
            ):

                geometry = grid[
                    (grid["row"] == r)
                    & (grid["col"] == c)
                ].iloc[0].geometry

                center = (
                    geometry.centroid
                )


                district_id = int(
                    np.argmin([
                        (r - dr) ** 2
                        + (c - dc) ** 2

                        for dr, dc
                        in district_centers
                    ])
                )


                inside = osm[
                    osm.intersects(
                        geometry
                    )
                ]


                land_use_features = (
                    self._extract_land_use_features(
                        inside
                    )
                )


                features = {

                    # Commercial/economic
                    "shops":
                        self._count(
                            inside,
                            "shop",
                        ),

                    "offices":
                        self._count(
                            inside,
                            "office",
                        ),

                    "commercial_amenities":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "restaurant",
                                "cafe",
                                "fast_food",
                                "bank",
                                "pharmacy",
                                "marketplace",
                            },
                        ),

                    # Public/services
                    "schools":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "school",
                                "college",
                                "university",
                            },
                        ),

                    "hospitals":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "hospital",
                                "clinic",
                            },
                        ),

                    "worship_places":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "place_of_worship",
                            },
                        ),

                    # Accessibility/transport
                    "roads":
                        self._count_values(
                            inside,
                            "highway",
                            {
                                "motorway",
                                "trunk",
                                "primary",
                                "secondary",
                                "tertiary",
                                "unclassified",
                                "residential",
                                "service",
                            }
                        ),

                    "transport_hubs":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "bus_station",
                                "ferry_terminal",
                            },
                        )
                        +
                         
                        self._count_values(
                             inside,
                             "public_transport",
                             {
                                 "station",
                                 "platform",
                                 "stop_position",
                             },
                        )
                        +

                        self._count_values(
                            inside,
                            "railway",
                            {
                                "station",
                                "halt",

                            },
                        ),    

                        

                    "intersections":
                        0.0,

                    "distance_to_main_road":
                        (
                            1e9
                            if main_roads is None
                            else float(
                                center.distance(
                                    main_roads
                                )
                            )
                        ),

                    "distance_to_city_center":
                        float(
                            center.distance(
                                city_center
                            )
                        ),

                    # Raw land-use evidence
                    **land_use_features,
                }


                row_cells.append(
                    Cell(
                        row=r,
                        col=c,
                        district_id=district_id,
                        land_use="no_data",
                        features=features,
                    )
                )

            cells.append(
                row_cells
            )


        # -------------------------------------------------
        # Initial FD classification
        # -------------------------------------------------

        self.classifier.classify_city(
            cells
        )


        # -------------------------------------------------
        # District objects
        # -------------------------------------------------

        districts = []

        for district_id in range(
            config.num_districts
        ):

            coords = [
                (
                    cell.row,
                    cell.col,
                )

                for row in cells
                for cell in row

                if (
                    cell.district_id
                    == district_id
                )
            ]

            districts.append(
                District(
                    district_id=district_id,
                    cell_coords=coords,
                )
            )


        return CityState(
            rows=config.grid_rows,
            cols=config.grid_cols,
            cells=cells,
            districts=districts,
        )


    # =====================================================
    # APPLY NAMED ACTION
    # =====================================================

    def apply_action(
        self,
        city: CityState,
        action_name: str,
        cell_coords: list[tuple[int, int]],
    ) -> CityState:
        """
        Use this method when the Agent sends:
        action name + target cells.
        """

        if (
            action_name
            not in self.ACTION_EFFECTS
        ):
            raise ValueError(
                "Unknown Action Bank action: "
                f"{action_name}"
            )

        changes = (
            self.ACTION_EFFECTS[
                action_name
            ]
        )

        for r, c in cell_coords:

            cell = city.cells[r][c]

            for feature, change in (
                changes.items()
            ):

                if (
                    feature
                    == "_remove_green_feature"
                ):

                    self._remove_one_green_feature(
                        cell
                    )

                    continue

                cell.features[
                    feature
                ] = max(
                    0.0,
                    float(
                        cell.features.get(
                            feature,
                            0.0,
                        )
                    )
                    + change,
                )

        # Ni is city-wide, so keep all cells consistent.
        self.classifier.classify_city(
            city.cells
        )

        return city


    # =====================================================
    # BACKWARD-COMPATIBLE FEATURE-CHANGE API = old method , should be removed from this file and the interfaces file
    # =====================================================

    def apply_cell_changes(
        self,
        city: CityState,
        cell_coords: list[tuple[int, int]],
        feature_changes: dict[str, float],
    ) -> CityState:
        """
        Retained because CityEnvironmentBase currently defines this method.

        New simulation code can prefer apply_action().
        """

        for r, c in cell_coords:

            cell = city.cells[r][c]

            for feature, change in (
                feature_changes.items()
            ):

                cell.features[
                    feature
                ] = max(
                    0.0,
                    float(
                        cell.features.get(
                            feature,
                            0.0,
                        )
                    )
                    + change,
                )

        self.classifier.classify_city(
            city.cells
        )

        return city


    # =====================================================
    # RENDER CURRENT CITY MAP
    # =====================================================

    

    def render_city_map(
        self,
        city: CityState,
        title: str,
        output_path: str,
    ) -> str:

        if (
            self.grid_gdf is None
            or self.osm_gdf is None
        ):
            raise RuntimeError(
                "generate() must be called "
                "before render_city_map()."
            )

        colors = {
            "residential":
                "lightcoral",

            "commercial":
                "gold",

            "industrial":
                "mediumpurple",

            "green":
                "lightgreen",

            "mixed_use":
                "lightskyblue",

            "no_data":
                "lightgray",
        }

        grid = (
            self.grid_gdf.copy()
        )

        grid["land_use"] = [
            city.cells[r][c].land_use

            for r in range(
                city.rows
            )
            for c in range(
                city.cols
            )
        ]

        grid["district_id"] = [
            city.cells[r][c].district_id

            for r in range(
                city.rows
            )
            for c in range(
                city.cols
            )
        ]

        fig, ax = plt.subplots(
            figsize=(12,12)
        )

        self.osm_gdf.plot(
            ax=ax,
            color="lightgray",
            edgecolor="gray",
            linewidth=0.3,
            alpha=0.5,
        )

        for land_use, color in (
            colors.items()
        ):

            selected = grid[
                grid["land_use"]
                == land_use
            ]

            if selected.empty:
                continue

            selected.plot(
                ax=ax,
                color=color,
                edgecolor="white",
                linewidth=0.3,
                alpha=0.65,
            )

        districts = grid.dissolve(
            by="district_id"
        )

        districts.boundary.plot(
            ax=ax,
            color="black",
            linewidth=1.5,
        )

        for district_id, row in (
            districts.iterrows()
        ):

            point = (
                row.geometry.centroid
            )

            ax.text(
                point.x,
                point.y,
                f"D{district_id}",
                ha="center",
                va="center",
                fontweight="bold",
            )

        legend = [
            mpatches.Patch(
                color=color,
                label=land_use.replace(
                    "_",
                    " ",
                ).title(),
            )

            for land_use, color
            in colors.items()
        ]

        ax.legend(
            handles=legend,
            loc="upper right",
        )

        ax.set_title(
            title
        )

        minx, miny, maxx, maxy = grid.total_bounds

        pad_x = (maxx -minx ) * 0.05
        pad_y = (maxy -miny )* 0.05

        ax.set_xlim(
            minx - pad_x,
            maxx+ pad_x,
        )

        ax.set_ylim(
            miny- pad_y,
            maxy + pad_y,
        )

        ax.set_aspect("equal")

        ax.set_axis_off()

        folder = os.path.dirname(
            output_path
        )

        if folder:

            os.makedirs(
                folder,
                exist_ok=True,
            )

        fig.savefig(
            output_path,
            bbox_inches="tight",
            dpi=200,
        )

        plt.close(
            fig
        )

        return output_path


    # =====================================================
    # RAW LAND-USE FEATURE EXTRACTION
    # =====================================================

    def _extract_land_use_features(
        self,
        inside,
    ) -> dict[str, float]:

        counts = {
            "residential_buildings": 0.0,
            "commercial_buildings": 0.0,
            "industrial_units": 0.0,
            "parks": 0.0,
            "green_areas": 0.0,
            "green_corridors": 0.0,
        }

        for _, feature in (
            inside.iterrows()
        ):

            building = self._tag(
                feature.get(
                    "building"
                )
            )

            landuse = self._tag(
                feature.get(
                    "landuse"
                )
            )

            leisure = self._tag(
                feature.get(
                    "leisure"
                )
            )

            natural = self._tag(
                feature.get(
                    "natural"
                )
            )


            if (
                building in {
                    "industrial",
                    "warehouse",
                    "factory",
                }
                or landuse
                == "industrial"
            ):

                counts[
                    "industrial_units"
                ] += 1.0

                continue


            if (
                leisure in {
                    "park",
                    "garden",
                    "nature_reserve",
                }
            ):

                counts[
                    "parks"
                ] += 1.0

                continue


            if (
                landuse in {
                    "grass",
                    "forest",
                    "meadow",
                    "farmland",
                    "recreation_ground",
                }
            ):

                counts[
                    "green_areas"
                ] += 1.0

                continue


            if (
                natural in {
                    "wood",
                    "grassland",
                   
                }
            ):
                counts[
                    "green_areas"
                ] += 1.0

                continue


            if (
                building in {
                    "commercial",
                    "retail",
                    "office",
                    "hotel",
                }
                or landuse in {
                    "commercial",
                    "retail",
                }
            ):

                counts[
                    "commercial_buildings"
                ] += 1.0

                continue


            if (
                building in {
                    "residential",
                    "apartments",
                    "house",
                    "detached",
                    "terrace",
                    "dormitory",
                    "semidetached_house",
                    "bungalow",
                }
                or landuse
                == "residential"
            ):

                counts[
                    "residential_buildings"
                ] += 1.0

        return counts


    # =====================================================
    # HELPERS
    # =====================================================

    def _remove_one_green_feature(
        self,
        cell,
    ):

        for feature in (
            "parks",
            "green_corridors",
            "green_areas",
        ):

            current = float(
                cell.features.get(
                    feature,
                    0.0,
                )
            )

            if current > 0.0:

                cell.features[
                    feature
                ] = max(
                    0.0,
                    current - 1.0,
                )

                return


    def _count(
        self,
        gdf,
        column,
    ) -> float:

        if column not in gdf.columns:
            return 0.0

        return float(
            gdf[column]
            .notna()
            .sum()
        )


    def _count_values(
        self,
        gdf,
        column,
        values,
    ) -> float:

        if column not in gdf.columns:
            return 0.0

        return float(
            gdf[column]
            .isin(values)
            .sum()
        )


    def _tag(
        self,
        value,
    ):

        if value is None:
            return None

        value = str(
            value
        ).strip().lower()

        if value in {
            "",
            "nan",
            "none",
            "<na>",
        }:
            return None

        return value