"""Tests for Scenario Configuration (capstone report, Section 4.2.2).

Scenario owns general settings and validation. User Interaction supplies the
map and agent choices; the Agents module owns predefined personalities.
"""

from pathlib import Path

import pytest
import yaml

from city_evolution_simulator.agents.agent_behavior import PERSONALITY_WEIGHTS
from city_evolution_simulator.interfaces import AgentSetup, ScenarioConfig
from city_evolution_simulator.scenario import CityScenarioConfig


GENERAL_KEYS = {
    "grid_rows", "grid_cols", "num_districts", "max_iterations",
    "alpha", "random_seed",
}
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "default_config.yaml"
CRITERIA = ("E", "P", "A", "L", "S")


def valid_agents():
    """Create one unique, predefined agent personality for each district."""
    return [
        AgentSetup(
            agent_id=index,
            agent_type=personality,
            district_id=index,
            neighbor_ids=[neighbor for neighbor in range(5)
                          if abs(neighbor - index) == 1],
            influence_rate=0.5,
            resistance_rate=0.5,
            user_criteria_weights={name: 0.2 for name in CRITERIA},
        )
        for index, personality in enumerate(PERSONALITY_WEIGHTS)
    ]


def valid_config(**changes):
    config = ScenarioConfig(map_source="city.osm", agents=valid_agents())
    for name, value in changes.items():
        setattr(config, name, value)
    return config


# 1. General simulation settings must come from default_config.yaml.

def test_default_yaml_contains_only_general_simulation_settings():
    contents = yaml.safe_load(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    assert isinstance(contents, dict)
    assert set(contents) == GENERAL_KEYS
    assert contents == {
        "grid_rows": 15,
        "grid_cols": 15,
        "num_districts": 5,
        "max_iterations": 30,
        "alpha": 0.5,
        "random_seed": 42,
    }


def test_build_config_automatically_loads_default_yaml():
    config = CityScenarioConfig().build_config("city.osm", [], {})
    assert (config.grid_rows, config.grid_cols, config.num_districts) == (15, 15, 5)
    assert (config.max_iterations, config.alpha, config.random_seed) == (30, 0.5, 42)


def test_build_config_loads_custom_general_yaml(tmp_path):
    path = tmp_path / "general.yaml"
    path.write_text(
        "grid_rows: 10\ngrid_cols: 10\nnum_districts: 5\n"
        "max_iterations: 12\nalpha: 0.3\nrandom_seed: 7\n",
        encoding="utf-8",
    )
    config = CityScenarioConfig().build_config(
        "another_city.osm", [], {"config_path": str(path)}
    )
    assert (config.grid_rows, config.grid_cols, config.num_districts) == (10, 10, 5)
    assert (config.max_iterations, config.alpha, config.random_seed) == (12, 0.3, 7)


def test_general_overrides_take_priority_over_yaml(tmp_path):
    path = tmp_path / "general.yaml"
    path.write_text("alpha: 0.8\nmax_iterations: 8\n", encoding="utf-8")
    config = CityScenarioConfig().build_config(
        "city.osm", [], {"config_path": str(path), "alpha": 0.2}
    )
    assert config.alpha == 0.2
    assert config.max_iterations == 8


def test_none_override_keeps_yaml_value(tmp_path):
    path = tmp_path / "general.yaml"
    path.write_text("alpha: 0.8\n", encoding="utf-8")
    config = CityScenarioConfig().build_config(
        "city.osm", [], {"config_path": str(path), "alpha": None}
    )
    assert config.alpha == 0.8


# 2. The map and agent setup must come from User Interaction, not YAML.

def test_build_config_uses_user_map_and_agent_inputs():
    setups = valid_agents()
    config = CityScenarioConfig().build_config(
        "chosen_by_user.osm", setups, {"max_iterations": 10}
    )
    assert config.map_source == "chosen_by_user.osm"
    assert config.agents == setups
    assert config.agents is not setups  # A separate list is constructed.
    assert config.max_iterations == 10


def test_build_config_allows_preliminary_configuration_without_agents():
    # Simulation.run() first builds a preliminary configuration to generate
    # the city; it collects agent choices and validates afterwards.
    config = CityScenarioConfig().build_config("city.osm", [], {})
    assert config.agents == []


@pytest.mark.parametrize("forbidden_key", [
    "map_source", "agents", "agent_type", "agent_personas",
    "personality_weights", "action_bank", "user_criteria_weights",
])
def test_build_config_rejects_non_general_overrides(forbidden_key):
    with pytest.raises(ValueError, match="non-general configuration overrides"):
        CityScenarioConfig().build_config("city.osm", [], {forbidden_key: "injected"})


@pytest.mark.parametrize("forbidden_key", [
    "map_source", "agents", "personality_weights", "action_bank",
])
def test_build_config_rejects_non_general_yaml_entries(tmp_path, forbidden_key):
    path = tmp_path / "general.yaml"
    path.write_text(f"grid_rows: 15\n{forbidden_key}: ignored\n", encoding="utf-8")
    with pytest.raises(ValueError, match="non-general fields"):
        CityScenarioConfig().build_config(
            "chosen_by_user.osm", [], {"config_path": str(path)}
        )


def test_build_config_rejects_non_mapping_yaml(tmp_path):
    path = tmp_path / "general.yaml"
    path.write_text("- first\n- second\n", encoding="utf-8")
    with pytest.raises(ValueError, match="must contain a mapping"):
        CityScenarioConfig().build_config("city.osm", [], {"config_path": str(path)})


def test_build_config_rejects_missing_yaml_file(tmp_path):
    with pytest.raises(ValueError, match="Unable to load general scenario settings"):
        CityScenarioConfig().build_config(
            "city.osm", [], {"config_path": str(tmp_path / "missing.yaml")}
        )


@pytest.mark.parametrize("bad_inputs", [None, "not a list", [object()]])
def test_build_config_rejects_bad_agent_setup_list(bad_inputs):
    with pytest.raises(ValueError, match="agent_setups"):
        CityScenarioConfig().build_config("city.osm", bad_inputs, {})


def test_build_config_rejects_non_string_map_source():
    with pytest.raises(ValueError, match="map_source"):
        CityScenarioConfig().build_config(None, [], {})


def test_build_config_rejects_invalid_overrides_container():
    with pytest.raises(ValueError, match="overrides"):
        CityScenarioConfig().build_config("city.osm", [], ["alpha"])


# 3. Each completed agent must have a unique, predefined personality.

def test_validate_accepts_five_distinct_predefined_personalities():
    CityScenarioConfig().validate(valid_config())


def test_validate_rejects_duplicate_predefined_personality():
    config = valid_config()
    config.agents[1].agent_type = config.agents[0].agent_type
    with pytest.raises(ValueError, match="Duplicate agent personality"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_unknown_personality():
    config = valid_config()
    config.agents[0].agent_type = "not_a_predefined_personality"
    with pytest.raises(ValueError, match="Unknown predefined agent personality"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_non_string_personality():
    config = valid_config()
    config.agents[0].agent_type = None
    with pytest.raises(ValueError, match="Unknown predefined agent personality"):
        CityScenarioConfig().validate(config)


def test_personality_registry_is_owned_by_agents_module(monkeypatch):
    # Register a personality only in Agents and ensure Scenario accepts it.
    # This guards against a second hardcoded personality list in Scenario.
    config = valid_config()
    monkeypatch.setitem(PERSONALITY_WEIGHTS, "test_predefined_persona", {
        name: 0.2 for name in CRITERIA
    })
    config.agents[0].agent_type = "test_predefined_persona"
    CityScenarioConfig().validate(config)


def test_personalities_not_remembered_between_scenarios():
    scenario = CityScenarioConfig()
    scenario.validate(valid_config())
    scenario.validate(valid_config())


# 4. Validate the scenario contract shared with the simulation engine.

def test_validate_rejects_missing_agent():
    with pytest.raises(ValueError, match="one agent"):
        CityScenarioConfig().validate(valid_config(agents=valid_agents()[:-1]))


def test_validate_rejects_duplicate_district_id():
    config = valid_config()
    config.agents[1].district_id = 0
    with pytest.raises(ValueError, match="Duplicate district_id"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_out_of_range_district_id():
    config = valid_config()
    config.agents[0].district_id = 5
    with pytest.raises(ValueError, match="Invalid district_id"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_duplicate_agent_id():
    config = valid_config()
    config.agents[1].agent_id = 0
    with pytest.raises(ValueError, match="Duplicate agent_id"):
        CityScenarioConfig().validate(config)


@pytest.mark.parametrize("attribute, value", [
    ("alpha", -0.1), ("alpha", 1.1), ("alpha", float("nan")),
])
def test_validate_rejects_invalid_alpha(attribute, value):
    with pytest.raises(ValueError, match="alpha"):
        CityScenarioConfig().validate(valid_config(**{attribute: value}))


@pytest.mark.parametrize("attribute, value", [
    ("grid_rows", 0), ("grid_cols", -1),
    ("num_districts", 0), ("max_iterations", 0),
    ("grid_rows", True),
])
def test_validate_rejects_invalid_positive_integer_fields(attribute, value):
    with pytest.raises(ValueError, match=attribute):
        CityScenarioConfig().validate(valid_config(**{attribute: value}))


def test_validate_rejects_non_divisible_grid():
    with pytest.raises(ValueError, match="divisible"):
        CityScenarioConfig().validate(valid_config(num_districts=4))


def test_validate_rejects_missing_map_from_user_interaction():
    with pytest.raises(ValueError, match="map source"):
        CityScenarioConfig().validate(valid_config(map_source=""))


@pytest.mark.parametrize("field_name, invalid_value", [
    ("influence_rate", -0.01), ("influence_rate", 1.2),
    ("resistance_rate", float("nan")), ("resistance_rate", True),
])
def test_validate_rejects_invalid_agent_rates(field_name, invalid_value):
    config = valid_config()
    setattr(config.agents[0], field_name, invalid_value)
    with pytest.raises(ValueError, match=field_name):
        CityScenarioConfig().validate(config)


def test_validate_accepts_default_empty_user_weights():
    config = valid_config()
    config.agents[0].user_criteria_weights = {}
    CityScenarioConfig().validate(config)


def test_validate_rejects_invalid_criteria_weight_sum():
    config = valid_config()
    config.agents[0].user_criteria_weights["E"] = 0.8
    with pytest.raises(ValueError, match="sum to 1"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_missing_criteria_weight():
    config = valid_config()
    del config.agents[0].user_criteria_weights["E"]
    with pytest.raises(ValueError, match="include E, P, A, L, and S"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_wrong_neighbor_id():
    config = valid_config()
    config.agents[0].neighbor_ids = [99]
    with pytest.raises(ValueError, match="existing agents"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_duplicate_neighbor_id():
    config = valid_config()
    config.agents[0].neighbor_ids = [1, 1]
    with pytest.raises(ValueError, match="duplicates"):
        CityScenarioConfig().validate(config)


def test_validate_rejects_agent_as_own_neighbor():
    config = valid_config()
    config.agents[0].neighbor_ids = [0]
    with pytest.raises(ValueError, match="own neighbor"):
        CityScenarioConfig().validate(config)
