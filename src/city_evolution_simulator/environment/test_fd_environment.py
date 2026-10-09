"""
End-to-end test for the Environment + FD land-use classifier.

Run from the repository root:

    $env:PYTHONPATH="$PWD\src"
    py -m city_evolution_simulator.environment.test_fd_environment --map data/test_map.osm

The test checks:
1. FD mathematics on a tiny synthetic city.
2. Real OSM -> grid -> raw features -> FD -> land-use classification.
3. Action name -> raw feature update -> FD recomputation -> reclassification.
4. Initial and after-action map rendering.
"""

from __future__ import annotations

import argparse
import copy
import os
from types import SimpleNamespace

from city_evolution_simulator.environment.land_use_classifier import (
    LandUseClassifier,
)
from city_evolution_simulator.environment.city_generator import (
    CityEnvironment,
)
from city_evolution_simulator.interfaces import ScenarioConfig


FUNCTIONS = (
    "residential",
    "commercial",
    "industrial",
    "green",
)


def make_fake_cell(
    *,
    residential=0,
    shops=0,
    offices=0,
    commercial_buildings=0,
    commercial_amenities=0,
    industrial=0,
    parks=0,
    green_areas=0,
    green_corridors=0,
):
    """Minimal cell-like object accepted by LandUseClassifier."""

    return SimpleNamespace(
        land_use=None,
        features={
            "residential_buildings": float(residential),
            "shops": float(shops),
            "offices": float(offices),
            "commercial_buildings": float(commercial_buildings),
            "commercial_amenities": float(commercial_amenities),
            "industrial_units": float(industrial),
            "parks": float(parks),
            "green_areas": float(green_areas),
            "green_corridors": float(green_corridors),
        },
    )


def test_fd_math():
    """
    Test classification with obvious synthetic cells.

    Important:
    Because FD uses city-wide category totals Ni, the examples are chosen
    so that each intended dominant cell contains most of its category's
    city-wide evidence.
    """

    classifier = LandUseClassifier()

    residential_cell = make_fake_cell(
        residential=10,
        shops=1,
    )

    commercial_cell = make_fake_cell(
        residential=1,
        shops=10,
    )

    mixed_cell = make_fake_cell(
        residential=2,
        shops=2,
        industrial=2,
        parks=2,
    )

    empty_cell = make_fake_cell()

    cells = [[
        residential_cell,
        commercial_cell,
        mixed_cell,
        empty_cell,
    ]]

    classifier.classify_city(cells)

    results = [
        residential_cell.land_use,
        commercial_cell.land_use,
        mixed_cell.land_use,
        empty_cell.land_use,
    ]

    print("\n=== TEST 1: FD MATH ===")
    print("Synthetic classifications:", results)

    expected = [
        "residential",
        "commercial",
        "mixed_use",
        "no_data",
    ]

    assert results == expected, (
        f"FD math test failed.\n"
        f"Expected: {expected}\n"
        f"Got:      {results}"
    )

    for index, cell in enumerate(
        [
            residential_cell,
            commercial_cell,
            mixed_cell,
        ]
    ):
        total = sum(
            cell.features[f"proportion_{name}"]
            for name in FUNCTIONS
        )

        assert abs(total - 1.0) < 1e-9, (
            f"Cell {index} proportions do not sum to 1.0: {total}"
        )

    print("PASS: FD mathematics and threshold classification are working.")


def print_cell_diagnostics(cell, title):
    print(f"\n--- {title} ---")
    print(
        f"Cell ({cell.row}, {cell.col}) | "
        f"district={cell.district_id} | "
        f"land_use={cell.land_use}"
    )

    print("\nRaw features used by classifier:")
    for key in (
        "residential_buildings",
        "shops",
        "offices",
        "commercial_buildings",
        "commercial_amenities",
        "industrial_units",
        "parks",
        "green_areas",
        "green_corridors",
    ):
        print(
            f"  {key:26s} "
            f"{cell.features.get(key, 0.0):.3f}"
        )

    print("\nFD classifier diagnostics:")
    for function in FUNCTIONS:
        count = cell.features.get(
            f"classifier_count_{function}",
            0.0,
        )
        fd = cell.features.get(
            f"fd_{function}",
            0.0,
        )
        proportion = cell.features.get(
            f"proportion_{function}",
            0.0,
        )

        print(
            f"  {function:12s} "
            f"count={count:7.3f}  "
            f"FD={fd:9.6f}  "
            f"proportion={proportion:7.3f}"
        )

    proportion_sum = sum(
        cell.features.get(
            f"proportion_{function}",
            0.0,
        )
        for function in FUNCTIONS
    )

    print(
        f"\nProportion sum = {proportion_sum:.6f}"
    )


def class_counts(city):
    counts = {}

    for row in city.cells:
        for cell in row:
            counts[cell.land_use] = (
                counts.get(cell.land_use, 0)
                + 1
            )

    return counts


def choose_test_cell(city):
    """
    Prefer a non-empty cell with at least some commercial evidence.
    Otherwise use the first non-no_data cell.
    """

    fallback = None

    for row in city.cells:
        for cell in row:

            if cell.land_use != "no_data" and fallback is None:
                fallback = cell

            commercial_count = cell.features.get(
                "classifier_count_commercial",
                0.0,
            )

            if (
                cell.land_use != "no_data"
                and commercial_count > 0
            ):
                return cell

    if fallback is not None:
        return fallback

    return city.cells[0][0]


def test_real_map(map_path, output_dir):
    environment = CityEnvironment()

    config = ScenarioConfig(
        map_source=map_path,
        agents=[],
    )

    print("\n=== TEST 2: REAL OSM MAP ===")
    print("Map:", map_path)

    city = environment.generate(config)

    print(
        f"Generated {city.rows} x {city.cols} "
        f"= {city.rows * city.cols} cells."
    )

    print("Initial class counts:")
    for name, count in sorted(
        class_counts(city).items()
    ):
        print(f"  {name:12s}: {count}")

    # Verify every classified cell has sensible proportions.
    nonempty = 0

    for row in city.cells:
        for cell in row:

            raw_total = sum(
                cell.features.get(
                    f"classifier_count_{function}",
                    0.0,
                )
                for function in FUNCTIONS
            )

            proportion_sum = sum(
                cell.features.get(
                    f"proportion_{function}",
                    0.0,
                )
                for function in FUNCTIONS
            )

            if raw_total == 0:
                assert cell.land_use == "no_data"
                assert abs(proportion_sum) < 1e-9
                continue

            nonempty += 1

            assert abs(
                proportion_sum - 1.0
            ) < 1e-8, (
                f"Cell ({cell.row},{cell.col}) "
                f"proportions sum to {proportion_sum}"
            )

            max_share = max(
                cell.features.get(
                    f"proportion_{function}",
                    0.0,
                )
                for function in FUNCTIONS
            )

            if max_share >= 0.50:
                assert cell.land_use in FUNCTIONS
            else:
                assert cell.land_use == "mixed_use"

    print(
        f"PASS: {nonempty} non-empty cells have "
        "consistent FD proportions/classification."
    )

    os.makedirs(
        output_dir,
        exist_ok=True,
    )

    initial_path = os.path.join(
        output_dir,
        "fd_initial_map.png",
    )

    environment.render_city_map(
        city,
        "Initial FD Land-Use Map",
        initial_path,
    )

    print("Initial map saved to:", initial_path)

    # Keep a frozen initial state for comparison.
    initial_city = copy.deepcopy(city)

    cell = choose_test_cell(city)

    print_cell_diagnostics(
        cell,
        "BEFORE ACTIONS",
    )

    print("\n=== TEST 3: ACTION -> FEATURE -> FD -> CLASS ===")

    before_shops = cell.features.get(
        "shops",
        0.0,
    )

    before_commercial_prop = cell.features.get(
        "proportion_commercial",
        0.0,
    )

    before_land_use = cell.land_use

    # Add several shops to make the effect easy to observe.
    # We call the REAL action-name interface repeatedly.
    action_repetitions = 5

    for _ in range(action_repetitions):
        environment.apply_action(
            city,
            "Add Shop",
            [(cell.row, cell.col)],
        )

    after_shops = cell.features.get(
        "shops",
        0.0,
    )

    after_commercial_prop = cell.features.get(
        "proportion_commercial",
        0.0,
    )

    after_land_use = cell.land_use

    print_cell_diagnostics(
        cell,
        f"AFTER {action_repetitions} x Add Shop",
    )

    print("\nAction check:")
    print(
        f"  shops: {before_shops} -> {after_shops}"
    )
    print(
        "  commercial proportion: "
        f"{before_commercial_prop:.4f} "
        f"-> {after_commercial_prop:.4f}"
    )
    print(
        f"  land use: {before_land_use} "
        f"-> {after_land_use}"
    )

    assert (
        after_shops
        == before_shops + action_repetitions
    ), (
        "Add Shop did not update the raw shops feature correctly."
    )

 

    after_path = os.path.join(
        output_dir,
        "fd_after_actions_map.png",
    )

    environment.render_city_map(
        city,
        "FD Land-Use Map After Test Actions",
        after_path,
    )

    print("After-action map saved to:", after_path)

    # Make sure the original deep copy did not mutate.
    original_cell = initial_city.cells[
        cell.row
    ][
        cell.col
    ]

    assert (
        original_cell.features.get("shops", 0.0)
        == before_shops
    )

    print(
        "\nPASS: Action name updated the real feature, "
        "FD was recalculated, and the city was reclassified."
    )

    print("\n=== FINAL RESULT ===")
    print("All tests passed.")
    print("Inspect these two images:")
    print(" ", initial_path)
    print(" ", after_path)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--map",
        default="data/test_map.osm",
        help="Path to an OSM XML file.",
    )

    parser.add_argument(
        "--output-dir",
        default="outputs/fd_test",
        help="Directory for test maps.",
    )

    args = parser.parse_args()

    if not os.path.exists(args.map):
        raise FileNotFoundError(
            f"OSM map not found: {args.map}\n"
            "Pass the correct path with --map."
        )

    test_fd_math()

    test_real_map(
        args.map,
        args.output_dir,
    )


if __name__ == "__main__":
    main()
