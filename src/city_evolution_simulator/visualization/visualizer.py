
import os
import sys
from pathlib import Path

for _parent in Path(__file__).resolve().parents:
    if (_parent / "city_evolution_simulator").is_dir():
        if str(_parent) not in sys.path:
            sys.path.insert(0, str(_parent))
        break

import numpy as np

from city_evolution_simulator.interfaces import (
    VisualizationBase,
    CityState,
    DistrictAgent,
    SimulationState,
    URBAN_CRITERIA,
    CityEnvironmentBase,
)


class CityVisualization(VisualizationBase):

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def _land_use_grid(
        self,
        city: CityState,
    ) -> np.ndarray:

        return np.array([
            [cell.land_use for cell in row]
            for row in city.cells
        ])

    def compute_clustering_index(
        self,
        city: CityState,
    ) -> float:

        grid = self._land_use_grid(city)

        h, w = grid.shape

        total_neighbors = 0
        matching_neighbors = 0

        for r in range(h):
            for c in range(w):

                current_type = grid[r, c]

                if current_type == "no_data":
                    continue

                for dr, dc in (
                    (-1, 0),
                    (1, 0),
                    (0, -1),
                    (0, 1),
                ):

                    nr = r + dr
                    nc = c + dc

                    if 0 <= nr < h and 0 <= nc < w:

                        neighbor_type = grid[nr, nc]

                        if neighbor_type == "no_data":
                            continue

                        total_neighbors += 1

                        if neighbor_type == current_type:
                            matching_neighbors += 1

        if total_neighbors == 0:
            return 0.0

        return matching_neighbors / total_neighbors

    def compute_land_use_distribution(
        self,
        city: CityState,
    ) -> dict[str, float]:

        grid = self._land_use_grid(city)

        total_cells = grid.size

        unique, counts = np.unique(
            grid,
            return_counts=True,
        )

        return {
            str(land_type):
                float(count) / total_cells * 100

            for land_type, count
            in zip(unique, counts)
        }

    def compute_diversity_convergence(
        self,
        agents: list[DistrictAgent],
    ) -> dict[str, float]:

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

                distances.append(
                    np.linalg.norm(
                        vectors[i] - vectors[j]
                    )
                )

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
        environment: CityEnvironmentBase,
    ) -> dict:

        if not history:
            return {}

        initial_state = history[0]
        final_state = history[-1]

        initial_path = os.path.join(
            self.output_dir,
            "initial_city_state.png",
        )

        final_path = os.path.join(
            self.output_dir,
            "final_city_state.png",
        )

        initial_map = environment.render_city_map(
            initial_state.city,
            "Initial City State",
            initial_path,
        )

        final_map = environment.render_city_map(
            final_state.city,
            "Final City State",
            final_path,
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


if __name__ == "__main__":
    from types import SimpleNamespace as NS

    types = [
        ["residential", "residential", "commercial"],
        ["residential", "no_data",     "commercial"],
        ["industrial",  "industrial",  "park"],
    ]
    fake_city = NS(
        cells=[[NS(land_use=t) for t in row] for row in types]
    )

   
    rng = np.random.default_rng(0)
    fake_agents = [
        NS(personality_weights={c: float(rng.random()) for c in URBAN_CRITERIA})
        for _ in range(4)
    ]

    viz = CityVisualization(output_dir="outputs")

    print("Clustering index:       ", viz.compute_clustering_index(fake_city))
    print("Land-use distribution:  ", viz.compute_land_use_distribution(fake_city))
    print("Diversity/convergence:  ", viz.compute_diversity_convergence(fake_agents))
    print("\nOK: visualizer works.")
