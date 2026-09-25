
import os
import numpy as np
import matplotlib.pyplot as plt

from city_evolution_simulator.interfaces import VisualizationBase, CityState


class CityVisualization(VisualizationBase):
    """
    Handles all the plotting + metrics stuff for the city simulation.
    Color scheme follows table 5.1 from the report (residential=yellow,
    commercial=blue, industrial=grey, green=green, mixed_use=red).
    """

    # RGB values (0-1 range, for imshow) — kept in one place so we don't
    # have two color dicts drifting out of sync like before
    LAND_USE_COLORS = {
        'residential': (1.0, 0.84, 0.0),   # yellow
        'commercial':  (0.12, 0.56, 1.0),  # blue
        'industrial':  (0.5, 0.5, 0.5),    # grey
        'green':       (0.13, 0.55, 0.13), # green
        'mixed_use':   (0.86, 0.08, 0.23), # red
    }

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def render_map(self, city: CityState, title: str):
        """Draws the city grid and saves it as a png, returns the file path."""
        grid = city.grid  # 2D array of land-use labels
        h, w = grid.shape
        rgb_grid = np.zeros((h, w, 3))

        for land_type, rgb in self.LAND_USE_COLORS.items():
            rgb_grid[grid == land_type] = rgb

        fig, ax = plt.subplots(figsize=(8, 8))
        ax.imshow(rgb_grid)
        ax.set_title(title)
        ax.axis('off')

        fname = title.lower().replace(' ', '_') + ".png"
        file_path = os.path.join(self.output_dir, fname)
        plt.savefig(file_path, bbox_inches='tight')
        plt.close(fig)

        return file_path

    def compute_clustering_index(self, city: CityState) -> float:
        """
        Rough spatial clustering index (section 5.3.1) — for each cell we
        check its 4 neighbors and count how many share the same land use.
        Not a real Moran's I, just a simple adjacency-agreement ratio.
        """
        grid = city.grid
        h, w = grid.shape
        total_neighbors = 0
        matching_neighbors = 0

        for r in range(h):
            for c in range(w):
                current_type = grid[r, c]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w:
                        total_neighbors += 1
                        if grid[nr, nc] == current_type:
                            matching_neighbors += 1

        if total_neighbors == 0:
            return 0.0
        return float(matching_neighbors / total_neighbors)

    def compute_land_use_distribution(self, city: CityState) -> dict:
        """Percentage of the grid taken up by each land-use type (eq. 5.1 / table 5.4).

        Values are percentages (0-100), so they sum to ~100 across land-use types.
        """
        grid = city.grid
        total_cells = grid.size
        unique, counts = np.unique(grid, return_counts=True)

        return {str(land_type): float(count) / total_cells * 100.0
                for land_type, count in zip(unique, counts)}

    def compute_diversity_convergence(self, agents: list) -> dict:
        """
        Diversity = mean pairwise Euclidean distance between agents' belief
        vectors (how spread out the population's beliefs are).
        Convergence = 1 / (1 + diversity) — bounded in (0, 1], approaches 1
        as agents' beliefs converge toward each other (diversity -> 0).
        """
        if not agents or len(agents) < 2:
            return {"diversity": 0.0, "convergence": 1.0}

        vectors = np.array([agent.belief_vector for agent in agents])
        n = len(vectors)
        distances = []

        for i in range(n):
            for j in range(i + 1, n):
                distances.append(np.linalg.norm(vectors[i] - vectors[j]))

        diversity = float(np.mean(distances))
        convergence = 1.0 / (1.0 + diversity)

        return {"diversity": diversity, "convergence": convergence}

    def render_summary(self, history: list) -> dict:
        """Runs everything above on the first/last states of a simulation run and packages it up."""
        if not history:
            return {}

        initial_state = history[0]
        final_state = history[-1]

        initial_map_path = self.render_map(initial_state, "Initial City State (Before)")
        final_map_path = self.render_map(final_state, "Final City State (After)")

        clustering = self.compute_clustering_index(final_state)
        land_distribution = self.compute_land_use_distribution(final_state)

        # not every state necessarily tracks agents, so fall back to empty list
        agents_convergence = self.compute_diversity_convergence(getattr(final_state, 'agents', []))

        return {
            "initial_map": initial_map_path,
            "final_map": final_map_path,
            "clustering_index": clustering,
            "land_use_distribution": land_distribution,
            "diversity_convergence": agents_convergence,
        }
