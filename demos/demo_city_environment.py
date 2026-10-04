import matplotlib.pyplot as plt
import geopandas as gpd
import numpy as np
import osmnx as ox

from shapely.geometry import box
from matplotlib.patches import Patch

from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.interfaces import ScenarioConfig


COLORS = {
    "residential": "lightcoral",
    "commercial": "gold",
    "industrial": "mediumpurple",
    "green": "lightgreen",
    "mixed_use": "lightskyblue",
    "no_data": "lightgray",
}


def main():

    # -------------------------------------------------
    # 1. Configuration
    # -------------------------------------------------

    config = ScenarioConfig(
        map_source="data/test_map.osm",
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=30,
        alpha=0.5,
        random_seed=42,
        agents=[],
    )

    # -------------------------------------------------
    # 2. Generate city environment
    # -------------------------------------------------

    environment = CityEnvironment()

    print("Loading Taif map...")
    print("Generating environment...")

    city = environment.generate(config)

    print("Done.\n")

    # -------------------------------------------------
    # 3. Print district sizes
    # -------------------------------------------------

    print("DISTRICTS")
    print("-" * 30)

    for district in city.districts:
        print(
            f"District {district.district_id}: "
            f"{len(district.cell_coords)} cells"
        )

    # -------------------------------------------------
    # 4. Count land-use classes
    # -------------------------------------------------

    counts = {
        land_use: 0
        for land_use in COLORS
    }

    for row in city.cells:
        for cell in row:
            counts[cell.land_use] += 1

    print("\nLAND USE")
    print("-" * 30)

    for land_use, count in counts.items():
        print(
            f"{land_use:12}: {count}"
        )

    # -------------------------------------------------
    # 5. Load Taif OSM again for visualization
    # -------------------------------------------------

    tags = {
        "building": True,
        "highway": True,
        "landuse": True,
    }

    osm = ox.features_from_xml(
        config.map_source,
        tags=tags,
    )

    # -------------------------------------------------
    # 6. Recreate the same 15x15 grid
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

    grid_data = []

    for r in range(config.grid_rows):
        for c in range(config.grid_cols):

            grid_data.append(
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
            )

    grid = gpd.GeoDataFrame(
        grid_data,
        crs=osm.crs,
    )

    # -------------------------------------------------
    # 7. Add classification and district results
    # -------------------------------------------------

    land_uses = []
    districts = []

    for row in city.cells:
        for cell in row:

            land_uses.append(
                cell.land_use
            )

            districts.append(
                cell.district_id
            )

    grid["land_use"] = land_uses
    grid["district"] = districts

    # -------------------------------------------------
    # 8. Create plot
    # -------------------------------------------------

    fig, ax = plt.subplots(
        figsize=(11, 10)
    )

    # Actual Taif OSM features
    osm.plot(
        ax=ax,
        color="gray",
        linewidth=0.5,
        alpha=0.5,
    )

    # -------------------------------------------------
    # 9. Plot classified cells
    # -------------------------------------------------

    for land_use, color in COLORS.items():

        subset = grid[
            grid["land_use"] == land_use
        ]

        if not subset.empty:

            subset.plot(
                ax=ax,
                facecolor=color,
                edgecolor="gray",
                linewidth=0.5,
                alpha=0.35,
            )

    # -------------------------------------------------
    # 10. Draw district boundaries
    # -------------------------------------------------

    district_shapes = grid.dissolve(
        by="district"
    )

    district_shapes.boundary.plot(
        ax=ax,
        color="black",
        linewidth=2.5,
    )

    # -------------------------------------------------
    # 11. Add district labels
    # -------------------------------------------------

    for district_id, district in (
        district_shapes.iterrows()
    ):

        point = (
            district.geometry
            .representative_point()
        )

        ax.text(
            point.x,
            point.y,
            f"D{district_id}",
            fontsize=12,
            fontweight="bold",
            ha="center",
            va="center",
        )

    # -------------------------------------------------
    # 12. Legend
    # -------------------------------------------------

    legend_items = [
        Patch(
            facecolor=color,
            edgecolor="gray",
            alpha=0.5,
            label=land_use.replace(
                "_",
                " ",
            ).title(),
        )
        for land_use, color
        in COLORS.items()
    ]

    ax.legend(
        handles=legend_items,
        title="Land Use",
        loc="upper right",
    )

    # -------------------------------------------------
    # 13. Final display
    # -------------------------------------------------

    ax.set_title(
        "Taif City Environment"
    )

    ax.set_axis_off()

    plt.tight_layout()

    plt.show()


if __name__ == "__main__":
    main()