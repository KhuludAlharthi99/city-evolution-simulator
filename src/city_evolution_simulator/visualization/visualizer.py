"""
Result Visualization module.

Produces the before/after maps (Figures 5.1/5.2, Table 5.1 color scheme)
and computes the map-level and agent-level evaluation metrics from
Section 5.3.1:
  - Spatial Clustering Index
  - Land-Use Distribution Change (Table 5.4)
  - Agent Diversity / Convergence (Euclidean distance between belief
    weight vectors)

Outputs (saved in output_dir):
  - initial_city_state.png     : map of the initial city
  - final_city_state.png       : map of the final city
  - comparison_summary.png     : NEW - one combined image with the initial
                                 map, final map, land-use distribution
                                 comparison chart and the key metrics

Integration notes:
  - simulation.py calls  visualization.render_summary(history)  -> dict
  - Maps are drawn here with matplotlib. If you pass a CityEnvironment
    instance (CityVisualization(environment=env)), its render_city_map()
    is used instead.
"""


import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path fix: lets this file run directly (Run button in VS Code). It walks up
# the folders until it finds the one that contains `city_evolution_simulator`
# (the `src` folder) and adds it to Python's search path.
# ---------------------------------------------------------------------------
for _parent in Path(__file__).resolve().parents:
    if (_parent / "city_evolution_simulator").is_dir():
        if str(_parent) not in sys.path:
            sys.path.insert(0, str(_parent))
        break

import numpy as np
from matplotlib.figure import Figure
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from city_evolution_simulator.interfaces import (
    VisualizationBase,
    CityState,
    LAND_USE_TYPES,
    URBAN_CRITERIA,
)

# TODO: make these match the Table 5.1 color scheme in the report.
LAND_USE_COLORS = {
    "residential": "#f4d35e",
    "commercial": "#ee6c4d",
    "industrial": "#7d7d8c",
    "green": "#6a994e",
    "mixed_use": "#b5838d",
}
UNCLASSIFIED_COLOR = "#e0e0e0"


class CityVisualization(VisualizationBase):

    def __init__(self, output_dir: str = "outputs", environment=None):
        self.output_dir = output_dir
        self.environment = environment
        os.makedirs(self.output_dir, exist_ok=True)

    # ------------------------------------------------------------
    # Metrics
    # ------------------------------------------------------------
    def compute_clustering_index(self, city: CityState) -> float:
        """CI = same-type neighboring pairs / all neighboring pairs
        (4-neighborhood, each pair counted once, unclassified cells skipped)."""
        grid = [[cell.land_use for cell in row] for row in city.cells]
        rows = len(grid)
        cols = len(grid[0]) if rows else 0

        same = 0
        total = 0
        for r in range(rows):
            for c in range(cols):
                a = grid[r][c]
                if a is None:
                    continue
                for dr, dc in ((1, 0), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if nr < rows and nc < cols:
                        b = grid[nr][nc]
                        if b is None:
                            continue
                        total += 1
                        if a == b:
                            same += 1

        return same / total if total else 0.0

    def compute_land_use_distribution(self, city: CityState) -> dict:
        """LU_k = (# cells of type k) / (total # cells) * 100.
        Always returns all five land-use types."""
        counts = {t: 0 for t in LAND_USE_TYPES}
        total = 0
        for row in city.cells:
            for cell in row:
                total += 1
                if cell.land_use is not None:
                    counts[cell.land_use] = counts.get(cell.land_use, 0) + 1

        if total == 0:
            return {t: 0.0 for t in counts}
        return {t: n / total * 100.0 for t, n in counts.items()}

    def compute_diversity_convergence(self, agents: list) -> dict:
        """Diversity = mean pairwise Euclidean distance between agents'
        belief_weights (E,P,A,L,S). Convergence = 1 / (1 + Diversity)."""
        if len(agents) < 2:
            return {"diversity": 0.0, "convergence": 1.0}

        vectors = np.array([
            [agent.belief_weights[k] for k in URBAN_CRITERIA]
            for agent in agents
        ])

        distances = [
            np.linalg.norm(vectors[i] - vectors[j])
            for i in range(len(vectors))
            for j in range(i + 1, len(vectors))
        ]

        diversity = float(np.mean(distances))
        return {
            "diversity": diversity,
            "convergence": 1.0 / (1.0 + diversity),
        }

    # ------------------------------------------------------------------
    # Map drawing (shared by the single maps and the combined image)
    # ------------------------------------------------------------------
    def _draw_map_on_axis(self, ax, city: CityState, title: str):
        """Draw a city map on an existing matplotlib axis."""
        types = list(LAND_USE_COLORS)
        unclassified = len(types)
        rows = len(city.cells)
        cols = len(city.cells[0]) if rows else 0

        grid = np.full((rows, cols), unclassified)
        for r in range(rows):
            for c in range(cols):
                lu = city.cells[r][c].land_use
                if lu in types:
                    grid[r, c] = types.index(lu)

        cmap = ListedColormap(
            [LAND_USE_COLORS[t] for t in types] + [UNCLASSIFIED_COLOR]
        )

        ax.imshow(grid, cmap=cmap, vmin=0, vmax=unclassified,
                  interpolation="nearest")

        # Thick black lines on district boundaries
        for r in range(rows):
            for c in range(cols):
                d = city.cells[r][c].district_id
                if c + 1 < cols and city.cells[r][c + 1].district_id != d:
                    ax.plot([c + 0.5, c + 0.5], [r - 0.5, r + 0.5],
                            color="black", linewidth=2)
                if r + 1 < rows and city.cells[r + 1][c].district_id != d:
                    ax.plot([c - 0.5, c + 0.5], [r + 0.5, r + 0.5],
                            color="black", linewidth=2)

        ax.set_title(title)
        ax.set_xticks([])
        ax.set_yticks([])

    def _render_map(self, city: CityState, title: str, output_path: str) -> str:
        if self.environment is not None:
            return self.environment.render_city_map(city, title, output_path)

        types = list(LAND_USE_COLORS)
        fig = Figure(figsize=(7, 6))
        ax = fig.add_subplot(111)
        self._draw_map_on_axis(ax, city, title)
        ax.legend(
            handles=[Patch(facecolor=LAND_USE_COLORS[t], label=t) for t in types],
            loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False,
        )

        folder = os.path.dirname(output_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        return output_path

    # ------------------------------------------------------------------
    # NEW: combined comparison image
    # ------------------------------------------------------------------
    def _render_comparison(self, first, last, output_path: str) -> str:
        """One image with: initial map | final map | land-use distribution
        bars (before vs after) and a text box with the key metrics."""
        types = list(LAND_USE_COLORS)

        init_dist = self.compute_land_use_distribution(first.city)
        final_dist = self.compute_land_use_distribution(last.city)
        init_ci = self.compute_clustering_index(first.city)
        final_ci = self.compute_clustering_index(last.city)
        init_dc = self.compute_diversity_convergence(first.agents)
        final_dc = self.compute_diversity_convergence(last.agents)

        fig = Figure(figsize=(16, 9))
        gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1], hspace=0.3,
                              wspace=0.15)

        # Top row: the two maps
        ax_initial = fig.add_subplot(gs[0, 0])
        ax_final = fig.add_subplot(gs[0, 1])
        self._draw_map_on_axis(ax_initial, first.city, "Initial City State")
        self._draw_map_on_axis(ax_final, last.city, "Final City State")

        fig.legend(
            handles=[Patch(facecolor=LAND_USE_COLORS[t], label=t) for t in types],
            loc="upper center", ncol=len(types), frameon=False,
            bbox_to_anchor=(0.5, 0.97),
        )

        # Bottom left: land-use distribution before vs after
        ax_bar = fig.add_subplot(gs[1, 0])
        x = np.arange(len(types))
        width = 0.38
        init_vals = [init_dist.get(t, 0.0) for t in types]
        final_vals = [final_dist.get(t, 0.0) for t in types]
        b1 = ax_bar.bar(x - width / 2, init_vals, width, label="Initial",
                        color="#adb5bd")
        b2 = ax_bar.bar(x + width / 2, final_vals, width, label="Final",
                        color="#343a40")
        for bars in (b1, b2):
            for bar in bars:
                ax_bar.annotate(
                    f"{bar.get_height():.1f}",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    ha="center", va="bottom", fontsize=8,
                )
        ax_bar.set_xticks(x)
        ax_bar.set_xticklabels(types)
        ax_bar.set_ylabel("Share of cells (%)")
        ax_bar.set_title("Land-Use Distribution Change")
        ax_bar.legend(frameon=False)

        # Bottom right: metrics table as text
        ax_txt = fig.add_subplot(gs[1, 1])
        ax_txt.axis("off")
        lines = [
            ("Metric", "Initial", "Final"),
            ("Clustering index", f"{init_ci:.3f}", f"{final_ci:.3f}"),
            ("Agent diversity", f"{init_dc['diversity']:.3f}",
             f"{final_dc['diversity']:.3f}"),
            ("Agent convergence", f"{init_dc['convergence']:.3f}",
             f"{final_dc['convergence']:.3f}"),
        ]
        table = ax_txt.table(cellText=lines[1:], colLabels=lines[0],
                             loc="center", cellLoc="center")
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 2)
        ax_txt.set_title("Evaluation Metrics")

        folder = os.path.dirname(output_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        return output_path

    # ------------------------------------------------------------------
    # Entry point used by simulation.py
    # ------------------------------------------------------------------
    def render_summary(self, history: list) -> dict:
        if not history:
            return {}

        first, last = history[0], history[-1]

        initial_map = self._render_map(
            first.city, "Initial City State",
            os.path.join(self.output_dir, "initial_city_state.png"),
        )
        final_map = self._render_map(
            last.city, "Final City State",
            os.path.join(self.output_dir, "final_city_state.png"),
        )
        comparison_image = self._render_comparison(
            first, last,
            os.path.join(self.output_dir, "comparison_summary.png"),
        )

        return {
            "initial_map": initial_map,
            "final_map": final_map,
            "comparison_image": comparison_image,
            "initial_clustering_index": self.compute_clustering_index(first.city),
            "final_clustering_index": self.compute_clustering_index(last.city),
            "initial_land_use_distribution":
                self.compute_land_use_distribution(first.city),
            "final_land_use_distribution":
                self.compute_land_use_distribution(last.city),
            "initial_diversity_convergence":
                self.compute_diversity_convergence(first.agents),
            "final_diversity_convergence":
                self.compute_diversity_convergence(last.agents),
        }


# ---------------------------------------------------------------------------
# Quick self-test with fake data (no other modules needed).
# Run:  python visualizer.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from types import SimpleNamespace as NS

    rng = np.random.default_rng(0)

    def fake_city(seed):
        r = np.random.default_rng(seed)
        return NS(cells=[
            [NS(land_use=str(r.choice(LAND_USE_TYPES)), district_id=row // 3)
             for _ in range(15)]
            for row in range(15)
        ])

    def fake_agents():
        return [
            NS(belief_weights={k: float(rng.random()) for k in URBAN_CRITERIA})
            for _ in range(5)
        ]

    history = [
        NS(city=fake_city(1), agents=fake_agents(), step=0),
        NS(city=fake_city(2), agents=fake_agents(), step=30),
    ]

    viz = CityVisualization(output_dir="outputs")
    summary = viz.render_summary(history)
    for k, v in summary.items():
        print(f"{k}: {v}")
    print("\nOK: check the PNG files in the 'outputs' folder.")
