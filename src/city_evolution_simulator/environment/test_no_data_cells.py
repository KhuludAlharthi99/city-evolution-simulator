"""
Diagnose why cells are classified as no_data.

"""

from __future__ import annotations

import argparse
from collections import Counter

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
        default=10,
        help="How many no_data cells to inspect in detail.",
    )

    args = parser.parse_args()

    env = CityEnvironment()

    config = ScenarioConfig(
        map_source=args.map,
        agents=[],
    )

    city = env.generate(config)

    no_data_cells = [
        cell
        for row in city.cells
        for cell in row
        if cell.land_use == "no_data"
    ]

    print("\n=== NO_DATA DIAGNOSTIC ===")
    print(f"Total cells: {city.rows * city.cols}")
    print(f"no_data cells: {len(no_data_cells)}")

    if not no_data_cells:
        print("No no_data cells found.")
        return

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
    )

    osm = osm.to_crs(
        env.grid_gdf.crs
    )

    ignored_counts = Counter()
    cells_with_any_osm = 0
    cells_truly_empty = 0

    print("\n=== SAMPLE NO_DATA CELLS ===")

    for index, cell in enumerate(no_data_cells):

        geometry = env.grid_gdf[
            (env.grid_gdf["row"] == cell.row)
            & (env.grid_gdf["col"] == cell.col)
        ].iloc[0].geometry

        inside = osm[
            osm.intersects(
                geometry
            )
        ]

        if inside.empty:
            cells_truly_empty += 1
        else:
            cells_with_any_osm += 1

        for _, feature in inside.iterrows():
            for column in TAG_COLUMNS:

                if column not in inside.columns:
                    continue

                value = clean_value(
                    feature.get(column)
                )

                if value is not None:
                    ignored_counts[
                        (column, value)
                    ] += 1

        if index < args.samples:
            print(
                f"\nCell ({cell.row}, {cell.col}) "
                f"| district={cell.district_id} "
                f"| OSM features={len(inside)}"
            )

            if inside.empty:
                print(
                    "  Truly empty: no intersecting OSM features."
                )
                continue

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

                if shown >= 20:
                    print("  ...")
                    break

            if shown == 0:
                print(
                    "  OSM features exist, but none of the inspected "
                    "tags had usable values."
                )

    print("\n=== SUMMARY ===")
    print(
        f"no_data cells with some OSM features: {cells_with_any_osm}"
    )
    print(
        f"no_data cells truly empty:             {cells_truly_empty}"
    )

    print("\nMost common tags present inside no_data cells:")

    for (column, value), count in ignored_counts.most_common(40):
        print(
            f"  {column:12s} {value:30s} {count}"
        )

    print(
        "\nInterpretation:\n"
        "- If many no_data cells are truly empty, the gray area is mainly due to sparse OSM data.\n"
        "- If many contain meaningful land-use-related tags, expand _extract_land_use_features().\n"
        "- Do NOT classify generic roads/services as land use only to reduce no_data."
    )


if __name__ == "__main__":
    main()

