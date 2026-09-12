"""
Tests for the City Environment Generation module.

Fill in assertions once CityEnvironment.generate / apply_cell_changes are
implemented.
"""

import pytest
from city_evolution_simulator.interfaces import ScenarioConfig
from city_evolution_simulator.environment import CityEnvironment


def make_config(**kw):
    base = dict(grid_rows=15, grid_cols=15, num_districts=5, random_seed=1)
    base.update(kw)
    return ScenarioConfig(**base)


def test_generate_not_implemented_yet():
    env = CityEnvironment()
    config = make_config()
    with pytest.raises(NotImplementedError):
        env.generate(config)

    # TODO once implemented, assert:
    #   - city.rows == config.grid_rows, city.cols == config.grid_cols
    #   - len(city.districts) == config.num_districts
    #   - every cell has a land_use in LAND_USE_TYPES
    #   - every district's cell_coords partition the grid with no overlap


def test_apply_cell_changes_reclassifies_cells():
    # TODO once implemented: generate a city, apply a feature change to a
    # cell (e.g. increment num_shops), and assert the cell's land_use can
    # change as a result.
    pass
