from unittest.mock import patch

from city_evolution_simulator.interfaces import (
    CityState,
    Cell,
    District,
)
from city_evolution_simulator.ui.interface import CityUserInteraction


def test_collect_agent_setup_returns_five_agents():
    rows = 15
    cols = 15

    cells = []
    districts = []

    for district_id in range(5):
        district_cells = []

        for row in range(district_id * 3, district_id * 3 + 3):
            for col in range(cols):
                district_cells.append((row, col))

        districts.append(
            District(
                district_id=district_id,
                cell_coords=district_cells,
            )
        )

    for row in range(rows):
        cell_row = []

        for col in range(cols):
            district_id = row // 3

            cell_row.append(
                Cell(
                    row=row,
                    col=col,
                    district_id=district_id,
                )
            )

        cells.append(cell_row)

    city = CityState(
        rows=rows,
        cols=cols,
        cells=cells,
        districts=districts,
    )

    ui = CityUserInteraction()

    # Empty input uses the default values for every prompt.
    with patch("builtins.input", return_value=""):
        setups = ui.collect_agent_setup(city)

    assert len(setups) == 5
    assert {setup.district_id for setup in setups} == {0, 1, 2, 3, 4}

    for setup in setups:
        assert 0 <= setup.influence_rate <= 1
        assert 0 <= setup.resistance_rate <= 1
        assert set(setup.user_criteria_weights) == {"E", "P", "A", "L", "S"}
