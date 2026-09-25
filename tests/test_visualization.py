"""
Tests for the Result Visualization module.
"""

import numpy as np
import pytest

from city_evolution_simulator.visualization import CityVisualization


class _FakeCity:
    """Minimal stand-in for CityState — just needs a .grid attribute."""
    def __init__(self, grid):
        self.grid = grid


class _FakeAgent:
    """Minimal stand-in for an agent — just needs a .belief_vector attribute."""
    def __init__(self, belief_vector):
        self.belief_vector = np.array(belief_vector)


def test_compute_clustering_index_range():
    viz = CityVisualization()

    # uniform grid -> every neighbor matches -> CI should be exactly 1.0
    uniform_grid = np.full((4, 4), "residential", dtype=object)
    ci = viz.compute_clustering_index(_FakeCity(uniform_grid))
    assert ci == pytest.approx(1.0)

    # mixed grid -> CI should still fall within [0, 1]
    mixed_grid = np.array([
        ["residential", "commercial"],
        ["industrial", "green"],
    ], dtype=object)
    ci_mixed = viz.compute_clustering_index(_FakeCity(mixed_grid))
    assert 0.0 <= ci_mixed <= 1.0


def test_compute_land_use_distribution_sums_to_100():
    viz = CityVisualization()

    grid = np.array([
        ["residential", "residential", "commercial", "industrial"],
        ["green", "mixed_use", "commercial", "residential"],
    ], dtype=object)

    distribution = viz.compute_land_use_distribution(_FakeCity(grid))

    assert sum(distribution.values()) == pytest.approx(100.0)


def test_compute_diversity_convergence_relationship():
    viz = CityVisualization()

    agents = [
        _FakeAgent([0.1, 0.2, 0.7]),
        _FakeAgent([0.4, 0.4, 0.2]),
        _FakeAgent([0.9, 0.05, 0.05]),
    ]

    result = viz.compute_diversity_convergence(agents)

    assert "diversity" in result
    assert "convergence" in result
    assert result["convergence"] == pytest.approx(1.0 / (1.0 + result["diversity"]))


def test_compute_diversity_convergence_single_agent_defaults():
    viz = CityVisualization()

    result = viz.compute_diversity_convergence([_FakeAgent([0.5, 0.5])])

    assert result["diversity"] == 0.0
    assert result["convergence"] == pytest.approx(1.0)
