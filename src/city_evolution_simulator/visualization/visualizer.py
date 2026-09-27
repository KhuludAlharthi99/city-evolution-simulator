"""
Result Visualization module.
Owner: _assign name_

Produces the before/after maps (Figures 5.1/5.2, Table 5.1 color scheme)
and computes the map-level and agent-level evaluation metrics from
Section 5.3.1:
  - Spatial Clustering Index
  - Land-Use Distribution Change (Table 5.4)
  - Agent Diversity / Convergence (Euclidean distance between belief
    weight vectors)

See VisualizationBase in interfaces.py for the exact contract and formulas.
"""


import os
import numpy as np
import matplotlib.pyplot as plt

from city_evolution_simulator.interfaces import (
    VisualizationBase,
    CityState,
    DistrictAgent,
    SimulationState,
    URBAN_CRITERIA,
)


class CityVisualization(VisualizationBase):
    """
    Handles maps and evaluation metrics for the city simulation.
    """

    LAND_USE_COLORS = {
        "residential": (1.0, 0.84, 0.0),
        "commercial": (0.12, 0.56, 1.0),
        "industrial": (0.5, 0.5, 0.5),
        "green": (0.13, 0.55, 0.13),
        "mixed_use": (0.86, 0.08, 0.23),
    }

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)


    def _land_use_grid(self, city: CityState) -> np.ndarray:
        """
        Convert CityState.cells into a 2D array of land-use labels.
        """

        return np.array([
            [cell.land_use for cell in row]
            for row in city.cells
        ])


    def render_map(
        self,
        city: CityState,
        title: str,
    ):
        """
        Draw the city land-use grid, save it as a PNG,
        and return the saved file path.
        """

        grid = self._land_use_grid(city)

        h, w = grid.shape
        rgb_grid = np.zeros((h, w, 3))

        for land_type, rgb in self.LAND_USE_COLORS.items():
            rgb_grid[grid == land_type] = rgb

        fig, ax = plt.subplots(figsize=(8, 8))

        ax.imshow(rgb_grid)
        ax.set_title(title)
        ax.axis("off")

        filename = (
            title.lower()
            .replace(" ", "_")
            .replace("(", "")
            .replace(")", "")
            + ".png"
        )

        file_path = os.path.join(
            self.output_dir,
            filename,
        )

        fig.savefig(
            file_path,
            bbox_inches="tight",
        )

        plt.close(fig)

        return file_path


    def compute_clustering_index(
        self,
        city: CityState,
    ) -> float:
        """
        Calculate a simple spatial clustering index.

        For each cell, compare its four direct neighbors and calculate
        the proportion that share the same land-use type.
        """

        grid = self._land_use_grid(city)

        h, w = grid.shape

        total_neighbors = 0
        matching_neighbors = 0

        for r in range(h):
            for c in range(w):

                current_type = grid[r, c]

                for dr, dc in (
                    (-1, 0),
                    (1, 0),
                    (0, -1),
                    (0, 1),
                ):
                    nr = r + dr
                    nc = c + dc

                    if 0 <= nr < h and 0 <= nc < w:

                        total_neighbors += 1

                        if grid[nr, nc] == current_type:
                            matching_neighbors += 1

        if total_neighbors == 0:
            return 0.0

        return float(
            matching_neighbors / total_neighbors
        )


    def compute_land_use_distribution(
        self,
        city: CityState,
    ) -> dict[str, float]:
        """
        Calculate the percentage of cells belonging to
        each land-use type.
        """

        grid = self._land_use_grid(city)

        total_cells = grid.size

        unique, counts = np.unique(
            grid,
            return_counts=True,
        )

        return {
            str(land_type):
                float(count) / total_cells * 100.0

            for land_type, count
            in zip(unique, counts)
        }


    def compute_diversity_convergence(
        self,
        agents: list[DistrictAgent],
    ) -> dict[str, float]:
        """
        Calculate personality diversity and convergence.

        Diversity:
            Mean pairwise Euclidean distance between agent
            personality-weight vectors.

        Convergence:
            1 / (1 + diversity)

        Higher convergence means agent personalities have
        become more similar.
        """

        if len(agents) < 2:
            return {
                "diversity": 0.0,
                "convergence": 1.0,
            }

        vectors = np.array([
            [
                agent.personality_weights[criterion]
                for criterion in URBAN_CRITERIA
            ]
            for agent in agents
        ])

        distances = []

        for i in range(len(vectors)):
            for j in range(i + 1, len(vectors)):

                distance = np.linalg.norm(
                    vectors[i] - vectors[j]
                )

                distances.append(distance)

        diversity = float(
            np.mean(distances)
        )

        convergence = (
            1.0 / (1.0 + diversity)
        )

        return {
            "diversity": diversity,
            "convergence": convergence,
        }


    def render_summary(
        self,
        history: list[SimulationState],
    ) -> dict:
        """
        Generate before/after maps and evaluation metrics
        for a completed simulation.
        """

        if not history:
            return {}

        initial_state = history[0]
        final_state = history[-1]

        initial_map = self.render_map(
            initial_state.city,
            "Initial City State",
        )

        final_map = self.render_map(
            final_state.city,
            "Final City State",
        )

        return {
            "initial_map": initial_map,
            "final_map": final_map,

            "initial_clustering_index":
                self.compute_clustering_index(
                    initial_state.city
                ),

            "final_clustering_index":
                self.compute_clustering_index(
                    final_state.city
                ),

            "initial_land_use_distribution":
                self.compute_land_use_distribution(
                    initial_state.city
                ),

            "final_land_use_distribution":
                self.compute_land_use_distribution(
                    final_state.city
                ),

            "initial_diversity_convergence":
                self.compute_diversity_convergence(
                    initial_state.agents
                ),

            "final_diversity_convergence":
                self.compute_diversity_convergence(
                    final_state.agents
                ),
        }
