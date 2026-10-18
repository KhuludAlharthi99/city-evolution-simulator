"""Tests for the User Interaction module (Section 4.2.1)."""

from pathlib import Path

import pytest

from city_evolution_simulator.interfaces import (
    Cell,
    CityState,
    District,
    SimulationState,
)
from city_evolution_simulator.scenario import CityScenarioConfig
from city_evolution_simulator.ui import CityUserInteraction


def mock_ui(responses, **kwargs):
    outputs = []
    answers = iter(responses)
    ui = CityUserInteraction(
        input_fn=lambda prompt: next(answers),
        output_fn=outputs.append,
        **kwargs,
    )
    return ui, outputs


def sample_city():
    cells = [
        [Cell(row=r, col=c, district_id=r, land_use="residential") for c in range(2)]
        for r in range(3)
    ]
    districts = [District(district_id=r, cell_coords=[(r, 0), (r, 1)]) for r in range(3)]
    return CityState(rows=3, cols=2, cells=cells, districts=districts)


def test_collect_map_input_accepts_an_osm_file(tmp_path):
    path = tmp_path / "town.osm"
    path.write_text("<osm></osm>")
    ui, _ = mock_ui([str(path)])
    assert Path(ui.collect_map_input()) == path


def test_collect_map_input_retries_when_file_does_not_exist(tmp_path):
    path = tmp_path / "valid.osm"
    path.write_text("<osm></osm>")
    ui, outputs = mock_ui([str(tmp_path / "missing.osm"), str(path)])
    assert Path(ui.collect_map_input()) == path
    assert any("File not found" in line for line in outputs)


def test_collect_map_input_rejects_unsupported_extension(tmp_path):
    wrong = tmp_path / "town.txt"
    wrong.write_text("some text")
    valid = tmp_path / "town.osm"
    valid.write_text("<osm></osm>")
    ui, outputs = mock_ui([str(wrong), str(valid)])
    assert Path(ui.collect_map_input()) == valid
    assert any(".osm or .xml" in line for line in outputs)


def test_preview_initial_map_reports_grid_and_districts():
    ui, outputs = mock_ui([])
    ui.preview_initial_map(sample_city())
    assert "Initial city: 3 x 2 cells" in outputs
    assert "District 1: 2 cells" in outputs
    assert "R R" in outputs


def test_collect_agent_setup_creates_one_agent_per_district():
    ui, _ = mock_ui([""] * 12)
    agents = ui.collect_agent_setup(sample_city())
    assert len(agents) == 3
    assert [agent.agent_id for agent in agents] == [0, 1, 2]
    assert [agent.district_id for agent in agents] == [0, 1, 2]
    assert [agent.neighbor_ids for agent in agents] == [[1], [0, 2], [1]]
    assert [agent.agent_type for agent in agents] == [
        "economic_growth", "residential_wellbeing", "mobility_oriented"
    ]
    assert all(sum(agent.user_criteria_weights.values()) == pytest.approx(1) for agent in agents)


def test_collect_agent_setup_allows_valid_custom_values():
    city = sample_city()
    city.districts = city.districts[:1]
    ui, _ = mock_ui(["4", "0.8", "0.3", "0.2,0.2,0.2,0.2,0.2"])
    agent = ui.collect_agent_setup(city)[0]
    assert agent.agent_type == "green"
    assert agent.influence_rate == 0.8
    assert agent.resistance_rate == 0.3
    assert agent.user_criteria_weights == dict.fromkeys(("E", "P", "A", "L", "S"), 0.2)


def test_invalid_rates_and_weights_prompt_again():
    city = sample_city()
    city.districts = city.districts[:1]
    ui, output = mock_ui(["", "1.1", "0.5", "-0.2", "0.4", "0.1,0.1,0.1,0.1,0.1", ""])
    agent = ui.collect_agent_setup(city)[0]
    assert agent.influence_rate == 0.5
    assert agent.resistance_rate == 0.4
    assert any("total must equal 1" in message for message in output)


def test_empty_district_list_is_rejected():
    city = sample_city()
    city.districts = []
    ui, _ = mock_ui([])
    with pytest.raises(ValueError, match="no districts"):
        ui.collect_agent_setup(city)


def test_duplicate_district_ids_are_rejected():
    city = sample_city()
    city.districts[1].district_id = 0
    ui, _ = mock_ui([])
    with pytest.raises(ValueError, match="unique"):
        ui.collect_agent_setup(city)


def test_on_round_displays_progress():
    ui, output = mock_ui([])
    ui.on_round(SimulationState(city=sample_city(), agents=[], step=5))
    assert "Completed simulation round 5" in output


def test_display_results_shows_summary():
    ui, output = mock_ui([])
    initial = SimulationState(city=sample_city(), agents=[], step=0)
    final = SimulationState(city=sample_city(), agents=[], step=4)
    ui.display_results(initial, final, {"final_clustering_index": 0.75})
    assert "Rounds completed: 4" in output
    assert "Final clustering index: 0.75" in output


def test_agent_setups_validate_with_scenario_module(tmp_path):
    map_file = tmp_path / "city.osm"
    map_file.write_text("<osm></osm>")
    city = sample_city()
    ui, _ = mock_ui([""] * 12)
    setups = ui.collect_agent_setup(city)
    scenario = CityScenarioConfig()
    config = scenario.build_config(
        str(map_file), setups,
        {"grid_rows": 3, "grid_cols": 2, "num_districts": 3},
    )
    scenario.validate(config)
