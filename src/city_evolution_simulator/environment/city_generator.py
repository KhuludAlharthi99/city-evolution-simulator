"""
City Environment Generation module.
Owner: _assign name_

Builds the 15x15 grid, partitions it into 5 districts, and classifies each
cell's land-use type using the two-stage process from Section 4.2.3:
  Stage 1: OSM land-use tags, where available (largest-area tag wins).
  Stage 2 (fallback): score each land-use category from the spatial
  features in Table 4.1 (see config/action_bank.yaml / report Table 4.1
  for the feature -> category mapping) and assign the highest score, or
  "mixed_use" if no category dominates.

See CityEnvironmentBase in interfaces.py for the exact contract.
"""

import os
import numpy as np
import geopandas as gpd
import osmnx as ox
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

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
        }

        osm = ox.features_from_xml(
            config.map_source,
            tags=tags,
        )

        if osm.empty:
            raise ValueError(
                "No usable OSM data."
            )


        # -------------------------------------------------
        # Create 15 x 15 grid
        # -------------------------------------------------

        minx, miny, maxx, maxy = osm.total_bounds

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

                for r in range(config.grid_rows)
                for c in range(config.grid_cols)
            ],
            crs=osm.crs,
        )


        # -------------------------------------------------
        # Project to metric CRS
        # -------------------------------------------------

        crs = grid.estimate_utm_crs()

        grid = grid.to_crs(crs)
        osm = osm.to_crs(crs)


        # Save for visualization later
        self.grid_gdf = grid.copy()
        self.osm_gdf = osm.copy()


        # -------------------------------------------------
        # Create district centers
        # -------------------------------------------------

        rng = np.random.default_rng(
            config.random_seed
        )

        all_cells = [
            (r, c)
            for r in range(config.grid_rows)
            for c in range(config.grid_cols)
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
        # Prepare classifier data
        # -------------------------------------------------

        pois = self.classifier.extract_pois(
            osm
        )

        city_center = (
            grid.geometry
            .union_all()
            .centroid
        )


        # -------------------------------------------------
        # Main roads
        # -------------------------------------------------

        main_roads = []

        if "highway" in osm.columns:

            for _, feature in osm.iterrows():

                highway = str(
                    feature.get("highway")
                ).lower()

                if highway in self.MAIN_ROADS:
                    main_roads.append(
                        feature.geometry
                    )

        main_roads = (
            unary_union(main_roads)
            if main_roads
            else None
        )


        # -------------------------------------------------
        # Build cells
        # -------------------------------------------------

        cells = []

        for r in range(config.grid_rows):

            row_cells = []

            for c in range(config.grid_cols):

                geometry = grid[
                    (grid["row"] == r)
                    & (grid["col"] == c)
                ].iloc[0].geometry

                center = geometry.centroid


                # Assign nearest district center
                district_id = int(
                    np.argmin([
                        (r - dr) ** 2
                        + (c - dc) ** 2

                        for dr, dc
                        in district_centers
                    ])
                )


                # OSM features intersecting cell
                inside = osm[
                    osm.intersects(
                        geometry
                    )
                ]


                # Initial functional scores
                scores = (
                    self.classifier
                    .initial_scores(
                        geometry,
                        pois,
                    )
                )


                class_features = (
                    self.classifier
                    .classification_features(
                        inside
                    )
                )


                # Initial classification
                land_use = (
                    self.classifier
                    .classify_scores(
                        scores,
                        has_features=(
                            not inside.empty
                        ),
                    )
                )


                features = {

                    "shops":
                        self._count(
                            inside,
                            "shop",
                        ),

                    "buildings":
                        self._count(
                            inside,
                            "building",
                        ),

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

                    "mosques":
                        self._count_values(
                            inside,
                            "amenity",
                            {
                                "place_of_worship",
                            },
                        ),

                    "parks":
                        self._count_values(
                            inside,
                            "leisure",
                            {
                                "park",
                                "garden",
                            },
                        ),

                    "roads":
                        self._count(
                            inside,
                            "highway",
                        ),

                    "intersections":
                        0.0,

                    "distance_to_main_road":
                        0.0
                        if main_roads is None
                        else float(
                            center.distance(
                                main_roads
                            )
                        ),

                    "distance_to_city_center":
                        float(
                            center.distance(
                                city_center
                            )
                        ),

                    **class_features,
                }


                # Save baseline values used
                # for reclassification after actions
                mapping = {
                    "residential":
                        "residential_buildings",

                    "commercial":
                        "commercial_facilities",

                    "industrial":
                        "industrial_facilities",

                    "green":
                        "green_features",
                }

                for function in mapping:

                    features[
                        f"_base_score_{function}"
                    ] = scores[
                        function
                    ]

                    features[
                        f"_base_{function}"
                    ] = class_features[
                        mapping[function]
                    ]


                row_cells.append(
                    Cell(
                        row=r,
                        col=c,
                        district_id=district_id,
                        land_use=land_use,
                        features=features,
                    )
                )

            cells.append(
                row_cells
            )


        # -------------------------------------------------
        # Build district objects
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

                if cell.district_id
                == district_id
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
    # APPLY ACTION + RECLASSIFY
    # =====================================================

    def apply_cell_changes(
        self,
        city: CityState,
        cell_coords: list[tuple[int, int]],
        feature_changes: dict[str, float],
    ) -> CityState:

        for r, c in cell_coords:

            cell = city.cells[r][c]

            for feature, change in (
                feature_changes.items()
            ):

                cell.features[
                    feature
                ] = max(
                    0.0,
                    cell.features.get(
                        feature,
                        0.0,
                    )
                    + change,
                )


            # Reclassify affected cell
            cell.land_use = (
                self.classifier
                .reclassify(
                    cell
                )
            )

        return city


    # =====================================================
    # RENDER MAP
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


        # Copy original real grid
        grid = self.grid_gdf.copy()


        # Insert CURRENT simulation classifications
        grid["land_use"] = [
            city.cells[r][c].land_use

            for r in range(city.rows)
            for c in range(city.cols)
        ]


        grid["district_id"] = [
            city.cells[r][c].district_id

            for r in range(city.rows)
            for c in range(city.cols)
        ]


        fig, ax = plt.subplots(
            figsize=(10, 10)
        )


        # -------------------------------------------------
        # OSM background
        # -------------------------------------------------

        self.osm_gdf.plot(
            ax=ax,
            color="lightgray",
            edgecolor="gray",
            linewidth=0.3,
            alpha=0.5,
        )


        # -------------------------------------------------
        # Land-use cells
        # -------------------------------------------------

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


        # -------------------------------------------------
        # District borders
        # -------------------------------------------------

        districts = grid.dissolve(
            by="district_id"
        )

        districts.boundary.plot(
            ax=ax,
            color="black",
            linewidth=1.5,
        )


        # District labels
        for district_id, row in (
            districts.iterrows()
        ):

            point = row.geometry.centroid

            ax.text(
                point.x,
                point.y,
                f"D{district_id}",
                ha="center",
                va="center",
                fontweight="bold",
            )


        # -------------------------------------------------
        # Legend
        # -------------------------------------------------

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

        ax.set_axis_off()


        # Make output directory if needed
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
    # HELPERS
    # =====================================================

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