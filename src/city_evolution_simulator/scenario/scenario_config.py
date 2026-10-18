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

        district_ids: set[int] = set()
        agent_ids: set[int] = set()
        for setup in config.agents:
            if not isinstance(setup, AgentSetup):
                raise ValueError("All entries in agents must be AgentSetup objects")
            if setup.agent_type not in AGENT_PERSONAS:
                raise ValueError(f"Unknown agent type: {setup.agent_type}")
            if isinstance(setup.district_id, bool) or not isinstance(setup.district_id, int):
                raise ValueError("district_id must be an integer")
            if not (0 <= setup.district_id < config.num_districts):
                raise ValueError(f"Invalid district_id: {setup.district_id}")
            if setup.district_id in district_ids:
                raise ValueError(f"Duplicate district_id: {setup.district_id}")
            district_ids.add(setup.district_id)

            if isinstance(setup.agent_id, bool) or not isinstance(setup.agent_id, int):
                raise ValueError("agent_id must be an integer")
            if setup.agent_id in agent_ids:
                raise ValueError(f"Duplicate agent_id: {setup.agent_id}")
            agent_ids.add(setup.agent_id)

            self._check_rate("influence_rate", setup.influence_rate)
            self._check_rate("resistance_rate", setup.resistance_rate)
            weights = setup.user_criteria_weights
            if not isinstance(weights, dict):
                raise ValueError("user_criteria_weights must be a dictionary")
            if weights:
                if set(weights) != set(URBAN_CRITERIA):
                    raise ValueError("User weights must include E, P, A, L, and S")
                for criterion, weight in weights.items():
                    self._check_rate(f"weight {criterion}", weight)
                if not isclose(sum(weights.values()), 1.0, abs_tol=1e-6):
                    raise ValueError("User criteria weights must sum to 1")

        for setup in config.agents:
            if not isinstance(setup.neighbor_ids, list):
                raise ValueError("neighbor_ids must be a list")
            if len(set(setup.neighbor_ids)) != len(setup.neighbor_ids):
                raise ValueError("neighbor_ids must not contain duplicates")
            if setup.agent_id in setup.neighbor_ids:
                raise ValueError("An agent cannot be its own neighbor")
            if any(
                isinstance(neighbor_id, bool)
                or not isinstance(neighbor_id, int)
                or neighbor_id not in agent_ids
                for neighbor_id in setup.neighbor_ids
            ):
                raise ValueError("neighbor_ids must reference existing agents")

    @staticmethod
    def _check_rate(name: str, value: float) -> None:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError(f"{name} must be a finite number between 0 and 1")
