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

from city_evolution_simulator.interfaces import VisualizationBase, CityState


class CityVisualization(VisualizationBase):
    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = output_dir

    def render_map(self, city: CityState, title: str):
        # See VisualizationBase.render_map (Table 5.1 color scheme:
        # residential=yellow, commercial=blue, industrial=grey, green=green,
        # mixed_use=red)
        raise NotImplementedError

    def compute_clustering_index(self, city: CityState) -> float:
        # See VisualizationBase.compute_clustering_index (Section 5.3.1)
        raise NotImplementedError

    def compute_land_use_distribution(self, city: CityState) -> dict:
        # See VisualizationBase.compute_land_use_distribution (Section 5.3.1, eq. 5.1, Table 5.4)
        raise NotImplementedError

    def compute_diversity_convergence(self, agents: list) -> dict:
        # See VisualizationBase.compute_diversity_convergence (Section 5.3.1)
        raise NotImplementedError

    def render_summary(self, history: list):
        # See VisualizationBase.render_summary (Section 4.2.6, 5.2, 5.3.1)
        # Should call render_map on the first and last states, plus all
        # three metric functions above, save outputs, and return a summary
        # dict/handle for the UI module to display.
        raise NotImplementedError
