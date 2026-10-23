"""Build and validate scenario inputs (capstone report, Section 4.2.2).

Only general simulation settings come from default_config.yaml.
The User Interaction module supplies the map and agent assignments.
Agent personality definitions remain owned by the Agents module.
"""

from math import isclose, isfinite
from pathlib import Path

import yaml

from city_evolution_simulator.agents.agent_behavior import PERSONALITY_WEIGHTS
from city_evolution_simulator.interfaces import (
    URBAN_CRITERIA,
    AgentSetup,
    ScenarioConfig,
    ScenarioConfigBase,
)


GENERAL_SETTINGS = (
    "grid_rows",
    "grid_cols",
    "num_districts",
    "max_iterations",
    "alpha",
    "random_seed",
)
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "default_config.yaml"


class CityScenarioConfig(ScenarioConfigBase):
    """Assemble general settings and user inputs without defining agents."""

    def build_config(
        self,
        map_source: str,
        agent_setups: list[AgentSetup],
        overrides: dict,
    ) -> ScenarioConfig:
        """Build a preliminary or completed configuration.

        The first call may supply no agents, for initial-map generation.
        Call validate() after the UI has provided the completed agent list.
        """
        if not isinstance(map_source, str):
            raise ValueError("map_source must be a string supplied by User Interaction")
        if not isinstance(agent_setups, list) or any(
            not isinstance(setup, AgentSetup) for setup in agent_setups
        ):
            raise ValueError("agent_setups must be a list of AgentSetup objects")
        if overrides is None:
            overrides = {}
        if not isinstance(overrides, dict):
            raise ValueError("overrides must be a dictionary")

        allowed_overrides = set(GENERAL_SETTINGS) | {"config_path"}
        unknown_overrides = set(overrides) - allowed_overrides
        if unknown_overrides:
            raise ValueError(
                f"Unknown or non-general configuration overrides: {sorted(unknown_overrides)}"
            )

        # The scenario module reads ONLY general values from YAML.
        # No map, agent assignments, personality weights or action bank here.
        config_path = overrides.get("config_path")
        if config_path is None:
            config_path = DEFAULT_CONFIG_PATH
        try:
            with Path(config_path).open("r", encoding="utf-8") as stream:
                saved_settings = yaml.safe_load(stream) or {}
        except (OSError, yaml.YAMLError) as exc:
            raise ValueError(f"Unable to load general scenario settings: {exc}") from exc

        if not isinstance(saved_settings, dict):
            raise ValueError("General scenario YAML must contain a mapping")
        non_general_keys = set(saved_settings) - set(GENERAL_SETTINGS)
        if non_general_keys:
            raise ValueError(
                f"General scenario YAML contains non-general fields: {sorted(non_general_keys)}"
            )

        settings = {key: saved_settings[key] for key in GENERAL_SETTINGS if key in saved_settings}
        settings.update(
            {key: overrides[key] for key in GENERAL_SETTINGS
             if key in overrides and overrides[key] is not None}
        )

        return ScenarioConfig(
            map_source=map_source,
            agents=list(agent_setups),
            **settings,
        )

    def validate(self, config: ScenarioConfig) -> None:
        """Reject invalid completed scenarios, including duplicate personas."""
        if not isinstance(config, ScenarioConfig):
            raise ValueError("config must be a ScenarioConfig")

        for key in ("grid_rows", "grid_cols", "num_districts", "max_iterations"):
            value = getattr(config, key)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{key} must be a positive integer")
        if isinstance(config.random_seed, bool) or not isinstance(config.random_seed, int):
            raise ValueError("random_seed must be an integer")
        if not isinstance(config.map_source, str) or not config.map_source.strip():
            raise ValueError("A map source must be provided by User Interaction")
        self._check_rate("alpha", config.alpha)

        if (config.grid_rows * config.grid_cols) % config.num_districts != 0:
            raise ValueError("Grid cell count must be divisible by num_districts")
        if not isinstance(config.agents, list) or len(config.agents) != config.num_districts:
            raise ValueError("Exactly one agent is required for each district")

        # Agent Behavior defines the valid personalities; Scenario only checks
        # user assignments, without copying personalities or their weights.
        known_personalities = set(PERSONALITY_WEIGHTS)
        used_personalities: set[str] = set()
        district_ids: set[int] = set()
        agent_ids: set[int] = set()

        for setup in config.agents:
            if not isinstance(setup, AgentSetup):
                raise ValueError("All agents must be AgentSetup objects")
            if not isinstance(setup.agent_type, str) or setup.agent_type not in known_personalities:
                raise ValueError(f"Unknown predefined agent personality: {setup.agent_type!r}")
            if setup.agent_type in used_personalities:
                raise ValueError(f"Duplicate agent personality: {setup.agent_type}")
            used_personalities.add(setup.agent_type)

            if isinstance(setup.district_id, bool) or not isinstance(setup.district_id, int):
                raise ValueError("district_id must be an integer")
            if not 0 <= setup.district_id < config.num_districts:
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
                for criterion, value in weights.items():
                    self._check_rate(f"weight {criterion}", value)
                if not isclose(sum(weights.values()), 1.0, rel_tol=0.0, abs_tol=1e-6):
                    raise ValueError("User criteria weights must sum to 1")

        for setup in config.agents:
            if not isinstance(setup.neighbor_ids, list):
                raise ValueError("neighbor_ids must be a list")
            if any(isinstance(n, bool) or not isinstance(n, int) for n in setup.neighbor_ids):
                raise ValueError("neighbor_ids must contain integer IDs")
            if len(set(setup.neighbor_ids)) != len(setup.neighbor_ids):
                raise ValueError("neighbor_ids must not contain duplicates")
            if setup.agent_id in setup.neighbor_ids:
                raise ValueError("An agent cannot be its own neighbor")
            if any(neighbor not in agent_ids for neighbor in setup.neighbor_ids):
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
