"""
Tests for the Result Visualization module.
"""

import pytest

from city_evolution_simulator.visualization import CityVisualization
from city_evolution_simulator.interfaces import (
    Cell,
    CityState,
    DistrictAgent,
    URBAN_CRITERIA,
)


def _make_city(land_use_grid):
    """Build a CityState from a plain list-of-lists of land_use strings."""
    rows = len(land_use_grid)
    cols = len(land_use_grid[0])
    cells = [
        [
            Cell(row=r, col=c, district_id=0, land_use=land_use_grid[r][c])
            for c in range(cols)
        ]
        for r in range(rows)
    ]
    return CityState(rows=rows, cols=cols, cells=cells, districts=[])


def _make_agent(agent_id, weights):
    """Build a DistrictAgent whose personality_weights dict is keyed by
    URBAN_CRITERIA (["E", "P", "A", "L", "S"]), matching visualizer.py's
    `agent.personality_weights[criterion] for criterion in URBAN_CRITERIA`."""
    personality_weights = dict(zip(URBAN_CRITERIA, weights))
    return DistrictAgent(
        agent_id=agent_id,
        agent_type="economic_growth",
        district_id=0,
        personality_weights=personality_weights,
        belief_weights=dict(personality_weights),
        user_criteria_weights={},
        influence_rate=0.5,
        resistance_rate=0.5,
        neighbor_ids=[],
    )


def test_compute_clustering_index_range():
    viz = CityVisualization()

    # uniform grid -> every neighbor matches -> CI should be exactly 1.0
    uniform_grid = [["residential"] * 4 for _ in range(4)]
    ci = viz.compute_clustering_index(_make_city(uniform_grid))
    assert ci == pytest.approx(1.0)

    # mixed grid -> CI should still fall within [0, 1]
    mixed_grid = [
        ["residential", "commercial"],
        ["industrial", "green"],
    ]
    ci_mixed = viz.compute_clustering_index(_make_city(mixed_grid))
    assert 0.0 <= ci_mixed <= 1.0


def test_compute_land_use_distribution_sums_to_100():
    viz = CityVisualization()

    grid = [
        ["residential", "residential", "commercial", "industrial"],
        ["green", "mixed_use", "commercial", "residential"],
    ]

    distribution = viz.compute_land_use_distribution(_make_city(grid))

    assert sum(distribution.values()) == pytest.approx(100.0)


def test_compute_diversity_convergence_relationship():
    viz = CityVisualization()

    agents = [
        _make_agent(1, [0.1, 0.2, 0.7, 0.3, 0.5]),
        _make_agent(2, [0.4, 0.4, 0.2, 0.1, 0.6]),
        _make_agent(3, [0.9, 0.05, 0.05, 0.2, 0.1]),
    ]

    result = viz.compute_diversity_convergence(agents)

    assert "diversity" in result
    assert "convergence" in result
    assert result["convergence"] == pytest.approx(1.0 / (1.0 + result["diversity"]))


def test_compute_diversity_convergence_single_agent_defaults():
    viz = CityVisualization()

    result = viz.compute_diversity_convergence(
        [_make_agent(1, [0.5, 0.5, 0.0, 0.0, 0.0])]
    )

    assert result["diversity"] == 0.0
    assert result["convergence"] == pytest.approx(1.0)

