"""
Scenario Configuration module.
Owner: _assign name_

Assembles the map input, agent setup (from the User Interaction module),
and any config-file/CLI overrides into one validated ScenarioConfig.

See ScenarioConfigBase in interfaces.py for the exact contract. Reference
default values live in config/default_config.yaml.
"""

from city_evolution_simulator.interfaces import (
    ScenarioConfigBase,
    ScenarioConfig,
    AgentSetup,
)


class CityScenarioConfig(ScenarioConfigBase):
    def build_config(self, map_source: str, agent_setups: list[AgentSetup], overrides: dict) -> ScenarioConfig:
        # See ScenarioConfigBase.build_config (Section 4.2.2)
        raise NotImplementedError

    def validate(self, config: ScenarioConfig) -> None:
        # See ScenarioConfigBase.validate (Section 4.2.2)
        # Minimum checks to implement:
        #   - len(config.agents) == config.num_districts, one agent per district
        #   - each AgentSetup.influence_rate / resistance_rate in [0, 1]
        #   - config.alpha in [0, 1]
        #   - (config.grid_rows * config.grid_cols) % config.num_districts == 0
        raise NotImplementedError
