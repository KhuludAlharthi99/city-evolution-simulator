"""
Tests for the Scenario Configuration module.

These are skeletons, not finished tests - fill in the assertions once
CityScenarioConfig is implemented. Keep at least one test per public
method in ScenarioConfigBase.
"""

import pytest
from city_evolution_simulator.scenario import CityScenarioConfig
from city_evolution_simulator.interfaces import AgentSetup


def test_build_config_combines_inputs():
    sc = CityScenarioConfig()
    agent_setups = [
        AgentSetup(agent_type="economic_growth", district_id=0,
                   influence_rate=0.5, resistance_rate=0.5),
    ]
    # TODO: once implemented, assert the resulting ScenarioConfig has the
    # expected map_source, agents list, etc.
    with pytest.raises(NotImplementedError):
        sc.build_config("dummy_map.osm", agent_setups, overrides={})


def test_validate_rejects_bad_alpha():
    sc = CityScenarioConfig()
    # TODO: once implemented, build a ScenarioConfig with alpha=1.5 and
    # assert validate() raises ValueError.
    pass


def test_validate_rejects_mismatched_district_count():
    sc = CityScenarioConfig()
    # TODO: once implemented, build a ScenarioConfig with fewer agents than
    # num_districts and assert validate() raises ValueError.
    pass
