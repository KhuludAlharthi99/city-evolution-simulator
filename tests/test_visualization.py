"""
Tests for the Result Visualization module.

Fill in assertions once CityVisualization's methods are implemented.
"""

import pytest
from city_evolution_simulator.visualization import CityVisualization


def test_compute_clustering_index_range():
    viz = CityVisualization()
    with pytest.raises(NotImplementedError):
        viz.compute_clustering_index(city=None)

    # TODO once implemented: assert the clustering index is always in [0, 1],
    # and that a perfectly uniform-land-use grid gives CI == 1.0.


def test_compute_land_use_distribution_sums_to_100():
    # TODO once implemented, assert the percentages returned by
    # compute_land_use_distribution sum to (approximately) 100.
    pass


def test_compute_diversity_convergence_relationship():
    # TODO once implemented, assert convergence == 1 / (1 + diversity)
    # for the same agent list.
    pass
