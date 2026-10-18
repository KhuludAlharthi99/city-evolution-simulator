"""Unit tests for scenario configuration (Section 4.2.2)."""

import pytest

from city_evolution_simulator.interfaces import (
    AGENT_PERSONAS,
    AgentSetup,
    ScenarioConfig,
)
from city_evolution_simulator.scenario import CityScenarioConfig


def valid_agents():
    return [
        AgentSetup(
            agent_id=i,
            agent_type=persona,
            district_id=i,
            neighbor_ids=[j for j in range(5) if j != i and abs(j - i) == 1],
            influence_rate=0.5,
            resistance_rate=0.5,
            user_criteria_weights={key: 0.2 for key in ("E", "P", "A", "L", "S")},
        )
        for i, persona in enumerate(AGENT_PERSONAS)
    ]


def valid_config(**changes):
    config = ScenarioConfig(map_source="data/test_map.osm", agents=valid_agents())
    for key, value in changes.items():
        setattr(config, key, value)
    return config


def test_build_config_combines_inputs_and_overrides():
    setups = valid_agents()
    config = CityScenarioConfig().build_config(
        "city.osm", setups, {"alpha": 0.7, "max_iterations": 10},
    )
    assert config.map_source == "city.osm"
    assert config.agents == setups
    assert config.agents is not setups
    assert config.grid_rows == 15
    assert config.alpha == 0.7
    assert config.max_iterations == 10


def test_build_config_preliminary_without_agents():
    config = CityScenarioConfig().build_config("city.osm", [], {})
    assert config.agents == []


def test_build_config_loads_yaml_and_ignores_none_overrides(tmp_path):
    path = tmp_path / "scenario.yaml"
    path.write_text("grid_rows: 10\ngrid_cols: 10\nnum_districts: 5\nalpha: 0.3\n", encoding="utf-8")
    config = CityScenarioConfig().build_config(
        "city.osm", [], {"config_path": str(path), "alpha": None, "max_iterations": 8},
    )
    assert (config.grid_rows, config.grid_cols, config.num_districts) == (10, 10, 5)
    assert config.alpha == 0.3
    assert config.max_iterations == 8


def test_validate_accepts_valid_configuration():
    CityScenarioConfig().validate(valid_config())


@pytest.mark.parametrize("bad_alpha", [-0.1, 1.1, float("nan")])
def test_validate_rejects_bad_alpha(bad_alpha):
    with pytest.raises(ValueError, match="alpha"):
        CityScenarioConfig().validate(valid_config(alpha=bad_alpha))


def test_validate_rejects_mismatched_district_count():
    with pytest.raises(ValueError, match="one agent"):
        CityScenarioConfig().validate(valid_config(agents=valid_agents()[:-1]))


def test_validate_rejects_duplicate_district():
    config = valid_config()
    config.agents[1].district_id = 0
    with pytest.raises(ValueError, match="Duplicate district_id"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_invalid_influence_rate():
    config = valid_config()
    config.agents[0].influence_rate = 1.4
    with pytest.raises(ValueError, match="influence_rate"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_invalid_user_weights():
    config = valid_config()
    config.agents[0].user_criteria_weights["E"] = 0.9
    with pytest.raises(ValueError, match="sum to 1"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_unknown_neighbor_id():
    config = valid_config()
    config.agents[0].neighbor_ids = [99]
    with pytest.raises(ValueError, match="existing agents"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_invalid_grid():
    with pytest.raises(ValueError, match="divisible"):
        CityScenarioConfig().validate(valid_config(num_districts=4))


def test_validate_rejects_missing_map_source():
    with pytest.raises(ValueError, match="map source"):
        CityScenarioConfig().validate(valid_config(map_source=""))
