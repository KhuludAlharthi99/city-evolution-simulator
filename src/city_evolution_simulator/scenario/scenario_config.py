"""Build and validate simulation scenarios (report Section 4.2.2).

The preliminary configuration can have no agents; the completed
configuration is validated after the UI has collected all agent setups.

The UI provides:
- map source
- agent-to-district assignments
- user criteria weights
- influence rates
- resistance rates
- neighboring agent IDs

The default_config.yaml file provides only general simulation parameters.
Agent personalities and the Action Bank are owned by the Agents module.
"""

from dataclasses import fields
from math import isclose, isfinite
from pathlib import Path

import yaml
DISTRICT_MODE = 5   # change to 5 or 15

from city_evolution_simulator.interfaces import (
    AGENT_PERSONAS,
    URBAN_CRITERIA,
    AgentSetup,
    ScenarioConfig,
    ScenarioConfigBase,
)


class CityScenarioConfig(ScenarioConfigBase):
    """Build and validate the configuration for one simulation run."""

    def build_config(
        self,
        map_source: str,
        agent_setups: list[AgentSetup],
        overrides: dict,
    ) -> ScenarioConfig:
        """
        Combine UI inputs with general simulation defaults.

        The map and agent configuration always come from the UI.

        The YAML configuration file is used only for general simulation
        parameters such as:

        - grid_rows
        - grid_cols
        - num_districts
        - max_iterations
        - alpha
        - random_seed

        An empty agent list is allowed during the initial map-preview stage.
        Call validate() after the UI has collected all agent setups.
        """

        # ---------------------------------------------------------
        # Validate basic arguments
        # ---------------------------------------------------------

        if not isinstance(map_source, str):
            raise ValueError(
                "map_source must be a string"
            )

        if (
            not isinstance(agent_setups, list)
            or not all(
                isinstance(agent, AgentSetup)
                for agent in agent_setups
            )
        ):
            raise ValueError(
                "agent_setups must be a list of AgentSetup"
            )

        if overrides is None:
            overrides = {}

        if not isinstance(overrides, dict):
            raise ValueError(
                "overrides must be a dictionary"
            )

        # ---------------------------------------------------------
        # Determine which ScenarioConfig fields may come from
        # default_config.yaml / overrides.
        #
        # Map and agents must always come from the UI.
        # ---------------------------------------------------------

        editable = {
            field.name
            for field in fields(ScenarioConfig)
        } - {
            "agents",
            "map_source",
        }

        unknown = (
            set(overrides)
            - editable
            - {"config_path"}
        )

        if unknown:
            raise ValueError(
                "Unknown configuration overrides: "
                f"{sorted(unknown)}"
            )

        # ---------------------------------------------------------
        # Load general simulation defaults from YAML
        # ---------------------------------------------------------

        loaded: dict = {}

        config_path = overrides.get(
            "config_path"
        )

        if config_path:

            path = Path(
                config_path
            )

            if not path.exists():
                raise ValueError(
                    f"Configuration file does not exist: "
                    f"{config_path}"
                )

            with path.open(
                "r",
                encoding="utf-8",
            ) as stream:

                loaded = (
                    yaml.safe_load(stream)
                    or {}
                )

            if not isinstance(
                loaded,
                dict,
            ):
                raise ValueError(
                    "YAML configuration must contain a mapping"
                )

        # ---------------------------------------------------------
        # Use only editable general simulation values from YAML
        # ---------------------------------------------------------

        values = {
            name: loaded[name]
            for name in editable
            if name in loaded
        }

        # ---------------------------------------------------------
        # Explicit overrides take priority over YAML defaults
        # ---------------------------------------------------------

        values.update(
            {
                name: value
                for name, value
                in overrides.items()
                if (
                    name in editable
                    and value is not None
                )
            }
        )

        # ---------------------------------------------------------
        # Map always comes directly from the UI.
        # No YAML fallback.
        # ---------------------------------------------------------

        selected_map = map_source

        # ---------------------------------------------------------
        # Build ScenarioConfig
        # ---------------------------------------------------------

        values["num_districts"] = DISTRICT_MODE
        return ScenarioConfig(
            map_source=selected_map,
            agents=list(agent_setups),
            **values,
        )

    # =============================================================
    # VALIDATION
    # =============================================================

    def validate(
        self,
        config: ScenarioConfig,
    ) -> None:
        """
        Validate the completed scenario before simulation starts.

        This validation should be called only after the UI has collected
        all agent configurations.
        """

        # ---------------------------------------------------------
        # Validate ScenarioConfig object
        # ---------------------------------------------------------

        if not isinstance(
            config,
            ScenarioConfig,
        ):
            raise ValueError(
                "config must be a ScenarioConfig"
            )

        # ---------------------------------------------------------
        # Validate general simulation parameters
        # ---------------------------------------------------------

        for name in (
            "grid_rows",
            "grid_cols",
            "num_districts",
            "max_iterations",
        ):

            value = getattr(
                config,
                name,
            )

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
            ):
                raise ValueError(
                    f"{name} must be a positive integer"
                )

        if (
            isinstance(config.random_seed, bool)
            or not isinstance(
                config.random_seed,
                int,
            )
        ):
            raise ValueError(
                "random_seed must be an integer"
            )

        # ---------------------------------------------------------
        # Validate map source
        # ---------------------------------------------------------

        if (
            not isinstance(
                config.map_source,
                str,
            )
            or not config.map_source.strip()
        ):
            raise ValueError(
                "Select a map source before starting the simulation"
            )

        # ---------------------------------------------------------
        # Validate alpha
        # ---------------------------------------------------------

        self._check_rate(
            "alpha",
            config.alpha,
        )

        # ---------------------------------------------------------
        # Validate grid / district relationship
        # ---------------------------------------------------------

        total_cells = (
            config.grid_rows
            * config.grid_cols
        )

        if (
            total_cells
            % config.num_districts
            != 0
        ):
            raise ValueError(
                "Grid cell count must be divisible by num_districts"
            )

        # ---------------------------------------------------------
        # Exactly one agent must control each district
        # ---------------------------------------------------------

        if (
            len(config.agents)
            != config.num_districts
        ):
            raise ValueError(
                "Exactly one agent is required for each district"
            )

        # ---------------------------------------------------------
        # Track uniqueness
        # ---------------------------------------------------------

        district_ids: set[int] = set()
        agent_ids: set[int] = set()
       #agent_types: set[str] = set()
        agent_type_counts = {
            agent_type:0
            for agent_type in AGENT_PERSONAS
        }
      

        # ---------------------------------------------------------
        # Validate every AgentSetup
        # ---------------------------------------------------------

        for setup in config.agents:

            if not isinstance(
                setup,
                AgentSetup,
            ):
                raise ValueError(
                    "All entries in agents must be AgentSetup objects"
                )

            # -----------------------------------------------------
            # Validate agent personality
            # -----------------------------------------------------

            if (
                setup.agent_type
                not in AGENT_PERSONAS
            ):
                raise ValueError(
                    f"Unknown agent type: "
                    f"{setup.agent_type}"
                )

            
            agent_type_counts[setup.agent_type] += 1
          

            # -----------------------------------------------------
            # Validate district ID
            # -----------------------------------------------------

            if (
                isinstance(
                    setup.district_id,
                    bool,
                )
                or not isinstance(
                    setup.district_id,
                    int,
                )
            ):
                raise ValueError(
                    "district_id must be an integer"
                )

            if not (
                0
                <= setup.district_id
                < config.num_districts
            ):
                raise ValueError(
                    "Invalid district_id: "
                    f"{setup.district_id}"
                )

            if (
                setup.district_id
                in district_ids
            ):
                raise ValueError(
                    "Duplicate district_id: "
                    f"{setup.district_id}"
                )

            district_ids.add(
                setup.district_id
            )

            # -----------------------------------------------------
            # Validate agent ID
            # -----------------------------------------------------

            if (
                isinstance(
                    setup.agent_id,
                    bool,
                )
                or not isinstance(
                    setup.agent_id,
                    int,
                )
            ):
                raise ValueError(
                    "agent_id must be an integer"
                )

            if (
                setup.agent_id
                in agent_ids
            ):
                raise ValueError(
                    "Duplicate agent_id: "
                    f"{setup.agent_id}"
                )

            agent_ids.add(
                setup.agent_id
            )

            # -----------------------------------------------------
            # Validate cultural evolution parameters
            # -----------------------------------------------------

            self._check_rate(
                "influence_rate",
                setup.influence_rate,
            )

            self._check_rate(
                "resistance_rate",
                setup.resistance_rate,
            )

            # -----------------------------------------------------
            # Validate user criteria weights
            # -----------------------------------------------------

            weights = (
                setup.user_criteria_weights
            )

            if not isinstance(
                weights,
                dict,
            ):
                raise ValueError(
                    "user_criteria_weights must be a dictionary"
                )

            if weights:

                if (
                    set(weights)
                    != set(URBAN_CRITERIA)
                ):
                    raise ValueError(
                        "User weights must include "
                        "E, P, A, L, and S"
                    )

                for (
                    criterion,
                    weight,
                ) in weights.items():

                    self._check_rate(
                        f"weight {criterion}",
                        weight,
                    )

                if not isclose(
                    sum(weights.values()),
                    1.0,
                    abs_tol=1e-6,
                ):
                    raise ValueError(
                        "User criteria weights must sum to 1"
                    )

        expected_count = 1 if DISTRICT_MODE == 5 else 3

        for agent_type, count in agent_type_counts.items():
            if count != expected_count:
                raise ValueError(
                    f"{agent_type} must be assigned exactly "
                    f"{expected_count} time(s)"
              )        

        # ---------------------------------------------------------
        # Validate neighbor IDs
        #
        # IMPORTANT:
        # neighbor_ids contain AGENT IDs, not district IDs.
        # ---------------------------------------------------------

        for setup in config.agents:

            if not isinstance(
                setup.neighbor_ids,
                list,
            ):
                raise ValueError(
                    "neighbor_ids must be a list"
                )

            # No duplicate neighbors.
            if (
                len(
                    set(setup.neighbor_ids)
                )
                != len(
                    setup.neighbor_ids
                )
            ):
                raise ValueError(
                    "neighbor_ids must not contain duplicates"
                )

            # Agent cannot neighbor itself.
            if (
                setup.agent_id
                in setup.neighbor_ids
            ):
                raise ValueError(
                    "An agent cannot be its own neighbor"
                )

            # Every neighbor ID must reference an existing agent.
            if any(
                isinstance(
                    neighbor_id,
                    bool,
                )
                or not isinstance(
                    neighbor_id,
                    int,
                )
                or neighbor_id
                not in agent_ids

                for neighbor_id
                in setup.neighbor_ids
            ):
                raise ValueError(
                    "neighbor_ids must reference existing agents"
                )

    # =============================================================
    # HELPER
    # =============================================================

    @staticmethod
    def _check_rate(
        name: str,
        value: float,
    ) -> None:
        """
        Validate numeric values that must remain between 0 and 1.
        """

        if (
            isinstance(value, bool)
            or not isinstance(
                value,
                (int, float),
            )
            or not isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError(
                f"{name} must be a finite number between 0 and 1"
            )