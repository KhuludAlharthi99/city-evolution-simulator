"""Build and validate simulation scenarios (report Section 4.2.2).

The preliminary configuration can have no agents; the completed
configuration is validated after the UI has collected all agent setups.
"""

from dataclasses import fields
from math import isclose, isfinite
from pathlib import Path

import yaml

from city_evolution_simulator.interfaces import (
    AGENT_PERSONAS,
    URBAN_CRITERIA,
    AgentSetup,
    ScenarioConfig,
    ScenarioConfigBase,
)


class CityScenarioConfig(ScenarioConfigBase):
    """Prepare scenario inputs without changing the shared interfaces."""

    def build_config(
        self,
        map_source: str,
        agent_setups: list[AgentSetup],
        overrides: dict,
    ) -> ScenarioConfig:
        """Combine UI inputs, optional YAML defaults, and CLI overrides.

        The UI's map and agent inputs take priority over the YAML file.
        An empty agent list is valid here for the map-preview stage.
        Call validate() after the user has selected their agents.
        """
        if not isinstance(map_source, str):
            raise ValueError("map_source must be a string")
        if not isinstance(agent_setups, list) or not all(
            isinstance(agent, AgentSetup) for agent in agent_setups
        ):
            raise ValueError("agent_setups must be a list of AgentSetup")
        if overrides is None:
            overrides = {}
        if not isinstance(overrides, dict):
            raise ValueError("overrides must be a dictionary")

        editable = {field.name for field in fields(ScenarioConfig)} - {
            "agents",
            "map_source",
        }
        unknown = set(overrides) - editable - {"config_path"}
        if unknown:
            raise ValueError(f"Unknown configuration overrides: {sorted(unknown)}")

        loaded: dict = {}
        config_path = overrides.get("config_path")
        if config_path:
            with Path(config_path).open("r", encoding="utf-8") as stream:
                loaded = yaml.safe_load(stream) or {}
            if not isinstance(loaded, dict):
                raise ValueError("YAML configuration must contain a mapping")

        # The YAML `agents` list is a reference example, not a replacement
        # for the setups selected by the user after map preview.
        values = {name: loaded[name] for name in editable if name in loaded}
        values.update(
            {name: value for name, value in overrides.items()
             if name in editable and value is not None}
        )
        selected_map = map_source or loaded.get("map_source", "")
        return ScenarioConfig(
            map_source=selected_map,
            agents=list(agent_setups),
            **values,
        )

    def validate(self, config: ScenarioConfig) -> None:
        """Raise ValueError for invalid final scenario inputs."""
        if not isinstance(config, ScenarioConfig):
            raise ValueError("config must be a ScenarioConfig")
        for name in ("grid_rows", "grid_cols", "num_districts", "max_iterations"):
            value = getattr(config, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if isinstance(config.random_seed, bool) or not isinstance(config.random_seed, int):
            raise ValueError("random_seed must be an integer")
        if not isinstance(config.map_source, str) or not config.map_source.strip():
            raise ValueError("Select a map source before starting the simulation")
        self._check_rate("alpha", config.alpha)

        total_cells = config.grid_rows * config.grid_cols
        if total_cells % config.num_districts != 0:
            raise ValueError("Grid cell count must be divisible by num_districts")
        if len(config.agents) != config.num_districts:
            raise ValueError("Exactly one agent is required for each district")
