"""
Result Visualization module.
Owner: _assign name_

Produces the before/after maps (Figures 5.1/5.2, Table 5.1 color scheme)
and computes the map-level and agent-level evaluation metrics from
Section 5.3.1:
  - Spatial Clustering Index
  - Land-Use Distribution Change (Table 5.4)
  - Agent Diversity / Convergence (Euclidean distance between personality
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
        """Return the city's land-use values as a 2D NumPy array."""
        return np.array([
            [
                cell.land_use if cell.land_use is not None else "no_data"
                for cell in row
            ]
            for row in city.cells
        ])

    def compute_clustering_index(
        self,
        city: CityState,
    ) -> float:
        """
        Spatial Clustering Index:
        same-type neighboring pairs / all valid neighboring pairs.

        Uses a 4-neighborhood, but only checks right and down so each
        neighboring pair is counted exactly once. "no_data" cells are skipped.
        """
        grid = self._land_use_grid(city)

        if grid.size == 0:
            return 0.0

        h, w = grid.shape

        total_neighbors = 0
        matching_neighbors = 0

        for r in range(h):
            for c in range(w):
                current_type = grid[r, c]

                if current_type == "no_data":
                    continue

                for dr, dc in (
                    (1, 0),
                    (0, 1),
                ):
                    nr = r + dr
                    nc = c + dc

                    if nr < h and nc < w:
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
        """
        Percentage of all city cells occupied by each observed land-use type.
        "no_data" is included so the returned percentages sum to 100%.
        """
        grid = self._land_use_grid(city)

        if grid.size == 0:
            return {}

        total_cells = grid.size

        unique, counts = np.unique(
            grid,
            return_counts=True,
        )

        return {
            str(land_type):
                float(count) / total_cells * 100.0
            for land_type, count in zip(unique, counts)
        }

    def compute_diversity_convergence(
        self,
        agents: list[DistrictAgent],
    ) -> dict[str, float]:
        """
        Agent-level behavioral metrics from the report.

        Diversity:
            Mean pairwise Euclidean distance between the agents' current
            personality weight vectors (E, P, A, L, S).

        Convergence:
            1 / (1 + Diversity)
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

    def render_land_use_distribution_figure(
        self,
        initial_city: CityState,
        final_city: CityState,
    ) -> str:
        initial = self.compute_land_use_distribution(initial_city)
        final = self.compute_land_use_distribution(final_city)

        preferred_order = [
            "residential",
            "commercial",
            "industrial",
            "green",
            "mixed_use",
            "no_data",
        ]

        land_types = [
            land_type
            for land_type in preferred_order
            if land_type in initial or land_type in final
        ]

        for land_type in sorted(set(initial) | set(final)):
            if land_type not in land_types:
                land_types.append(land_type)

        initial_values = [initial.get(t, 0.0) for t in land_types]
        final_values = [final.get(t, 0.0) for t in land_types]

        x = np.arange(len(land_types))
        width = 0.38

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(x - width / 2, initial_values, width, label="Initial")
        ax.bar(x + width / 2, final_values, width, label="Final")

        ax.set_title("Land-Use Distribution Change")
        ax.set_xlabel("Land-Use Type")
        ax.set_ylabel("Share of Cells (%)")
        ax.set_xticks(x)
        ax.set_xticklabels(
            [t.replace("_", " ").title() for t in land_types],
            rotation=20,
            ha="right",
        )
        ax.legend()
        ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()

        output_path = os.path.join(
            self.output_dir,
            "land_use_distribution_change.png",
        )
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return output_path

    def render_behavioral_evolution_figure(
        self,
        history: list[SimulationState],
    ) -> str:
        rounds = []
        diversity = []
        convergence = []

        for state in history:
            metrics = self.compute_diversity_convergence(state.agents)
            rounds.append(state.step)
            diversity.append(metrics["diversity"])
            convergence.append(metrics["convergence"])

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(rounds, diversity, marker="o", markersize=3, label="Diversity")
        ax.plot(rounds, convergence, marker="o", markersize=3, label="Convergence")
        ax.set_title("Agent Diversity and Convergence Across Rounds")
        ax.set_xlabel("Simulation Round")
        ax.set_ylabel("Metric Value")
        ax.set_xticks(rounds)
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()

        output_path = os.path.join(
            self.output_dir,
            "behavioral_evolution.png",
        )
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return output_path

    def render_clustering_evolution_figure(
        self,
        history: list[SimulationState],
    ) -> str:
        rounds = []
        clustering = []

        for state in history:
            rounds.append(state.step)
            clustering.append(self.compute_clustering_index(state.city))

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(rounds, clustering, marker="o", markersize=3)
        ax.set_title("Spatial Clustering Index Across Rounds")
        ax.set_xlabel("Simulation Round")
        ax.set_ylabel("Clustering Index")
        ax.set_xticks(rounds)
        ax.set_ylim(0, 1)
        ax.grid(alpha=0.25)
        fig.tight_layout()

        output_path = os.path.join(
            self.output_dir,
            "clustering_evolution.png",
        )
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return output_path

    def render_test_figures(
        self,
        history: list[SimulationState],
    ) -> dict[str, str]:
        if not history:
            return {}

        return {
            "land_use_figure": self.render_land_use_distribution_figure(
                history[0].city,
                history[-1].city,
            ),
            "behavior_figure": self.render_behavioral_evolution_figure(history),
            "clustering_figure": self.render_clustering_evolution_figure(history),
        }

    def render_summary(
        self,
        history: list[SimulationState],
        environment: CityEnvironmentBase,
    ) -> dict:
        """
        Render the initial/final city maps using the Environment module and
        return all evaluation metrics needed by the Results interface.
        """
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
