"""
Inspect OSM tags inside cells classified as residential, commercial,
industrial, green, mixed_use, or no_data.

"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict

import osmnx as ox

from city_evolution_simulator.environment.city_generator import CityEnvironment
from city_evolution_simulator.interfaces import ScenarioConfig


TAG_COLUMNS = (
    "building",
    "landuse",
    "amenity",
    "shop",
    "leisure",
    "highway",
    "office",
    "religion",
    "natural",
    "tourism",
    "man_made",
)


def clean_value(value):
    if value is None:
        return None

    value = str(value).strip()

    if value.lower() in {
        "",
        "nan",
        "none",
        "<na>",
    }:
        return None

    return value


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--map",
        default="data/test_map.osm",
        help="Path to OSM XML file.",
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="Number of cells to print for each land-use class.",
    )

    args = parser.parse_args()

    env = CityEnvironment()

    config = ScenarioConfig(
        map_source=args.map,
        agents=[],
    )

    city = env.generate(config)

    tags = {
        "building": True,
        "landuse": True,
        "amenity": True,
        "shop": True,
        "leisure": True,
        "highway": True,
        "office": True,
        "religion": True,
        "natural": True,
        "tourism": True,
        "man_made": True,
    }

    osm = ox.features_from_xml(
        args.map,
        tags=tags,
    ).to_crs(
        env.grid_gdf.crs
    )

    class_cells = defaultdict(list)
    class_tag_counts = defaultdict(Counter)

    for row in city.cells:
        for cell in row:

            class_cells[
                cell.land_use
            ].append(cell)

            geometry = env.grid_gdf[
                (env.grid_gdf["row"] == cell.row)
                & (env.grid_gdf["col"] == cell.col)
            ].iloc[0].geometry

            inside = osm[
                osm.intersects(
                    geometry
                )
            ]

            for _, feature in inside.iterrows():
                for column in TAG_COLUMNS:

                    if column not in inside.columns:
                        continue

                    value = clean_value(
                        feature.get(column)
                    )

                    if value is not None:
                        class_tag_counts[
                            cell.land_use
                        ][
                            (column, value)
                        ] += 1

    print("\n=== LAND-USE TAG DIAGNOSTIC ===")

    order = (
        "residential",
        "commercial",
        "industrial",
        "green",
        "mixed_use",
        "no_data",
    )

    for land_use in order:

        cells = class_cells.get(
            land_use,
            [],
        )

        print(
            f"\n\n===== {land_use.upper()} ====="
        )
        print(
            f"Cells classified as {land_use}: {len(cells)}"
        )

        print("\nMost common OSM tags in these cells:")

        for (column, value), count in (
            class_tag_counts[
                land_use
            ].most_common(25)
        ):
            print(
                f"  {column:12s} "
                f"{value:30s} "
                f"{count}"
            )

        print("\nSample cells:")

        for cell in cells[:args.samples]:

            print(
                f"\nCell ({cell.row}, {cell.col}) "
                f"| district={cell.district_id}"
            )

            print(
                "  classifier counts:"
            )

            for function in (
                "residential",
                "commercial",
                "industrial",
                "green",
            ):

                print(
                    f"    {function:12s} "
                    f"count="
                    f"{cell.features.get(f'classifier_count_{function}', 0.0):.3f} "
                    f"proportion="
                    f"{cell.features.get(f'proportion_{function}', 0.0):.3f}"
                )

            geometry = env.grid_gdf[
                (env.grid_gdf["row"] == cell.row)
                & (env.grid_gdf["col"] == cell.col)
            ].iloc[0].geometry

            inside = osm[
                osm.intersects(
                    geometry
                )
            ]

            shown = 0

            for _, feature in inside.iterrows():

                values = []

                for column in TAG_COLUMNS:

                    if column not in inside.columns:
                        continue

                    value = clean_value(
                        feature.get(column)
                    )

                    if value is not None:
                        values.append(
                            f"{column}={value}"
                        )

                if values:
                    print(
                        "  - " + ", ".join(values)
                    )
                    shown += 1

                #if shown >= 15:
                #    print("  ...")
                #    break

   


if __name__ == "__main__":
    main()
