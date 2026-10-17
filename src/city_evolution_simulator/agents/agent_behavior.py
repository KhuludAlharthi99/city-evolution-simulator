"""
Agent Behavior Processing module.

This is the largest module. It covers all five subsections:
  1) Urban criteria computation      -> compute_district_state
  2) Characterizing the agents        -> initialize_agents (Table 4.2)
  3) Local performance calculation    -> compute_local_performance
  4) Proposing an action              -> get_feasible_actions, select_action, apply_action
  5) Handoff to cultural evolution    -> handled by simulation.py calling
                                          cultural_evolution.step(), then
                                          re-running select_action with the
                                          agent's (possibly updated) belief_weights.

See AgentBehaviorBase in interfaces.py for the exact contract and formulas.
The five agent personas and their Table 4.2 weights are provided as
reference data in config/agent_personas.yaml - load them here rather than
hardcoding.
The action bank (Table 4.3: names, categories, cell-cost ranges) is
provided as reference data in config/action_bank.yaml - the *effect* of
each action (delta on E/P/A/L/S) is NOT provided; that's for you to define
and justify.
"""

from copy import deepcopy
from typing import Optional

from city_evolution_simulator.interfaces import (
    AgentBehaviorBase,
    DistrictAgent,
    District,
    CityState,
    ScenarioConfig,
    ActionChoice,
    CityEnvironmentBase,
)


PERSONALITY_WEIGHTS = {
    "economic_growth": {
        "E": 0.55,
        "P": 0.05,
        "A": 0.20,
        "L": 0.05,
        "S": 0.15,
    },
    "residential_wellbeing": {
        "E": 0.05,
        "P": 0.15,
        "A": 0.10,
        "L": 0.55,
        "S": 0.15,
    },
    "mobility_oriented": {
        "E": 0.10,
        "P": 0.05,
        "A": 0.60,
        "L": 0.10,
        "S": 0.15,
    },
    "green": {
        "E": 0.05,
        "P": 0.55,
        "A": 0.05,
        "L": 0.30,
        "S": 0.05,
    },
    "industrial_productivity": {
        "E": 0.65,
        "P": 0.00,
        "A": 0.25,
        "L": 0.00,
        "S": 0.10,
    },
}


ACTION_CELL_REQUIREMENTS = {
    "Add Shop": (1, 1),
    "Build Commercial Center": (3, 5),
    "Remove Shop": (1, 1),
    "Add Residential Building": (1, 3),
    "Remove Residential Building": (1, 1),
    "Build Industrial Zone": (4, 6),
    "Remove Industrial Unit": (1, 1),
    "Add School": (2, 3),
    "Add Hospital": (3, 5),
    "Remove School": (1, 1),
    "Remove Hospital": (1, 1),
    "Add Public Transport Hub": (1, 2),
    "Expand Road Access": (2, 3),
    "Remove Road Access": (1, 1),
    "Develop Urban Park": (3, 6),
    "Create Green Corridor": (2, 4),
    "Remove Green Area": (1, 1),
}


ACTION_FEATURE_CHANGES = {
    "Add Shop": {"shops": 1},
    "Remove Shop": {"shops": -1},
    "Add Residential Building": {"buildings": 1},
    "Remove Residential Building": {"buildings": -1},
    "Build Industrial Zone": {"industrial": 1},
    "Remove Industrial Unit": {"industrial": -1},
    "Add School": {"schools": 1},
    "Add Hospital": {"hospitals": 1},
    "Remove School": {"schools": -1},
    "Remove Hospital": {"hospitals": -1},
    "Add Public Transport Hub": {"roads": 1},
    "Expand Road Access": {"roads": 1},
    "Remove Road Access": {"roads": -1},
    "Develop Urban Park": {"parks": 1},
    "Create Green Corridor": {"parks": 1},
    "Remove Green Area": {"parks": -1},
}


CRITERIA = ["E", "P", "A", "L", "S"]


class DistrictAgentBehavior(AgentBehaviorBase):

    def initialize_agents(
        self,
        config: ScenarioConfig,
        city: CityState,
    ) -> list[DistrictAgent]:
        """Create and initialize district agents."""

        agents = []

        for setup in config.agents:

            personality = deepcopy(
                PERSONALITY_WEIGHTS.get(
                    setup.agent_type,
                    {criterion: 0.0 for criterion in CRITERIA},
                )
            )

            agent = DistrictAgent(
                agent_id=setup.agent_id,
                agent_type=setup.agent_type,
                district_id=setup.district_id,
                personality_weights=personality,
                belief_weights=deepcopy(personality),
                user_criteria_weights=deepcopy(
                    setup.user_criteria_weights
                ),
                influence_rate=setup.influence_rate,
                resistance_rate=setup.resistance_rate,
                neighbor_ids=list(setup.neighbor_ids),
            )

            agents.append(agent)

        return agents

    def compute_urban_criteria(
        self,
        district: District,
        city: CityState,
    ) -> dict[str, float]:
        """Compute E, P, A, L and S for a district."""

        cells = [
            city.cells[row][col]
            for row, col in district.cell_coords
            if 0 <= row < city.rows
            and 0 <= col < city.cols
        ]

        if not cells:
            criteria = {
                "E": 0.0,
                "P": 0.0,
                "A": 0.0,
                "L": 0.0,
                "S": 0.0,
            }

            district.criteria = criteria
            return criteria

        total = float(len(cells))

        def feature(cell, *names):
            for name in names:
                if name in cell.features:
                    return float(
                        cell.features.get(name, 0.0)
                    )
            return 0.0

        commercial_ratio = sum(
            cell.land_use == "commercial"
            for cell in cells
        ) / total

        residential_ratio = sum(
            cell.land_use == "residential"
            for cell in cells
        ) / total

        industrial_ratio = sum(
            cell.land_use == "industrial"
            for cell in cells
        ) / total

        green_coverage = sum(
            cell.land_use == "green"
            for cell in cells
        ) / total

        shop_density = sum(
            feature(cell, "shops", "num_shops")
            for cell in cells
        ) / total

        road_density = sum(
            feature(cell, "roads")
            for cell in cells
        ) / total

        intersection_density = sum(
            feature(cell, "intersections")
            for cell in cells
        ) / total

        main_road_accessibility = sum(
            1.0 / (
                1.0
                + feature(
                    cell,
                    "distance_to_main_road",
                    "dist_to_main_road",
                )
            )
            for cell in cells
        ) / total

        main_road_exposure = road_density

        distance_to_center = sum(
            feature(
                cell,
                "distance_to_city_center",
                "dist_to_center",
            )
            for cell in cells
        ) / total

        center_accessibility = (
            1.0 / (1.0 + distance_to_center)
        )

        school_access = sum(
            feature(
                cell,
                "schools",
                "num_schools",
            )
            for cell in cells
        ) / total

        healthcare_access = sum(
            feature(
                cell,
                "hospitals",
                "num_hospitals",
                "num_clinics",
            )
            for cell in cells
        ) / total

        worship_access = sum(
            feature(
                cell,
                "mosques",
                "num_mosques",
            )
            for cell in cells
        ) / total

        commercial_access = shop_density

        park_access = sum(
            feature(
                cell,
                "parks",
                "num_parks",
            )
            for cell in cells
        ) / total

        service_availability = (
            school_access
            + healthcare_access
            + worship_access
            + commercial_access
            + park_access
        )

        pollution_level = (
            main_road_exposure
            + industrial_ratio
            - green_coverage
        )

        economic_value = (
            commercial_ratio
            + shop_density
            + main_road_accessibility
        )

        accessibility = (
            road_density
            + intersection_density
            + center_accessibility
        )

        livability = (
            green_coverage
            + residential_ratio
            + service_availability
            - pollution_level
        )

        criteria = {
            "E": float(economic_value),
            "P": float(pollution_level),
            "A": float(accessibility),
            "L": float(livability),
            "S": float(service_availability),
        }

        district.criteria = criteria

        return criteria

    def _get_blended_weights(
        self,
        agent: DistrictAgent,
        config: ScenarioConfig,
    ) -> dict[str, float]:
        """Combine agent beliefs with user preferences."""

        alpha = config.alpha

        weights = {}

        for criterion in CRITERIA:

            agent_weight = agent.belief_weights.get(
                criterion,
                0.0,
            )

            user_weight = agent.user_criteria_weights.get(
                criterion,
                0.0,
            )

            weights[criterion] = (
                alpha * agent_weight
                + (1.0 - alpha) * user_weight
            )

        return weights

    def compute_local_performance(
        self,
        agent: DistrictAgent,
        criteria: dict[str, float],
        config: ScenarioConfig,
    ) -> float:
        """Calculate local performance using blended weights."""

        weights = self._get_blended_weights(
            agent,
            config,
        )

        performance = (
            weights["E"] * criteria.get("E", 0.0)
            - weights["P"] * criteria.get("P", 0.0)
            + weights["A"] * criteria.get("A", 0.0)
            + weights["L"] * criteria.get("L", 0.0)
            + weights["S"] * criteria.get("S", 0.0)
        )

        return float(performance)

    def get_feasible_actions(
        self,
        district: District,
        city: CityState,
    ) -> list[ActionChoice]:
        """
        Generate feasible action-location combinations.

        Actions are checked against district size and available
        cell locations. Removal actions are additionally checked
        against existing cell features.
        """

        available_cells = [
            coord
            for coord in district.cell_coords
            if (
                0 <= coord[0] < city.rows
                and 0 <= coord[1] < city.cols
            )
        ]

        if not available_cells:
            return []

        feasible_actions = []

        for action_name, (
            min_cells,
            max_cells,
        ) in ACTION_CELL_REQUIREMENTS.items():

            if len(available_cells) < min_cells:
                continue

            changes = ACTION_FEATURE_CHANGES.get(
                action_name,
                {},
            )

            # Use the minimum required number of cells.
            target_count = min(
                max(min_cells, 1),
                len(available_cells),
            )

            candidate_starts = [
                0,
                len(available_cells) // 3,
                len(available_cells) // 2,
                max(
                    0,
                    len(available_cells) - target_count,
                ),
            ]

            seen_locations = set()

            for start in candidate_starts:

                end = start + target_count

                if end > len(available_cells):
                    continue

                target_cells = available_cells[start:end]

                if len(target_cells) < min_cells:
                    continue

                target_key = tuple(target_cells)

                if target_key in seen_locations:
                    continue

                seen_locations.add(target_key)

                # Validate removal actions.
                if action_name.startswith("Remove"):

                    valid = True

                    for coord in target_cells:

                        cell = city.cells[
                            coord[0]
                        ][coord[1]]

                        for feature_name, amount in changes.items():

                            if amount < 0:

                                current_value = float(
                                    cell.features.get(
                                        feature_name,
                                        0.0,
                                    )
                                )

                                if current_value <= 0:
                                    valid = False
                                    break

                        if not valid:
                            break

                    if not valid:
                        continue

                feasible_actions.append(
                    ActionChoice(
                        action_name=action_name,
                        target_cells=list(target_cells),
                        feature_changes=deepcopy(changes),
                    )
                )

        return feasible_actions

    def select_action(
        self,
        agent: DistrictAgent,
        district: District,
        city: CityState,
        feasible_actions: list[ActionChoice],
        current_performance: float,
        config: ScenarioConfig,
        environment: CityEnvironmentBase,
    ) -> Optional[ActionChoice]:
        """
        Select the feasible action that provides the highest
        local performance improvement.

        Each action is simulated on a temporary copy of the city.
        The resulting local performance is compared with the
        current performance.

        The action with the highest positive performance
        improvement is selected.
        """

        if not feasible_actions:
            return None

        best_action = None
        best_improvement = 0.0

        for action in feasible_actions:

            # Simulate the action on a copy of the city.
            temporary_city = deepcopy(city)

            try:
                temporary_city = environment.apply_cell_changes(
                    temporary_city,
                    action.target_cells,
                    action.feature_changes,
                )
            except Exception:
                continue

            # Find the affected district after applying the action.
            temporary_district = next(
                (
                    d
                    for d in temporary_city.districts
                    if d.district_id == district.district_id
                ),
                None,
            )

            if temporary_district is None:
                continue

            # Recalculate the district criteria.
            new_criteria = self.compute_urban_criteria(
                temporary_district,
                temporary_city,
            )

            # Calculate the new local performance.
            new_performance = self.compute_local_performance(
                agent,
                new_criteria,
                config,
            )

            # Calculate the improvement.
            performance_improvement = (
                new_performance - current_performance
            )

            # Select the action with the highest
            # Local Performance Improvement.
            if performance_improvement > best_improvement:
                best_improvement = performance_improvement
                best_action = action

        # If no action improves local performance,
        # do not perform an action.
        return best_action