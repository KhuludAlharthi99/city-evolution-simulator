"""
Agent Behavior Processing module.

This module controls district agents, their preferences,
urban criteria, feasible actions, and action selection.
"""

import random
from copy import deepcopy
from itertools import combinations, islice
from pathlib import Path
from typing import Optional

import yaml

from city_evolution_simulator.interfaces import (
    AgentBehaviorBase,
    DistrictAgent,
    District,
    CityState,
    ScenarioConfig,
    ActionChoice,
    CityEnvironmentBase,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = PROJECT_ROOT / "config"


# Load agent personalities from YAML
with open(CONFIG_DIR / "agent_personas.yaml", "r", encoding="utf-8") as file:
    PERSONALITY_WEIGHTS = yaml.safe_load(file)


# Load the action bank from YAML
with open(CONFIG_DIR / "action_bank.yaml", "r", encoding="utf-8") as file:
    ACTION_BANK_CONFIG = yaml.safe_load(file)


# Flatten action categories into one dictionary
ACTION_BANK = {}

for category_actions in ACTION_BANK_CONFIG.values():
    for action in category_actions:
        ACTION_BANK[action["name"]] = action


# Limit candidate locations for large multi-cell actions
MAX_TARGET_GROUPS_PER_SIZE = 50

# Tolerance used when comparing improvements (tie-breaking)
EPS = 1e-9


# Define how each action changes cell features
ACTION_FEATURES = {
    "Add Shop": {"shops": 1},
    "Build Commercial Center": {"shops": 1},
    "Remove Shop": {"shops": -1},

    "Add Residential Building": {"buildings": 1},
    "Remove Residential Building": {"buildings": -1},

    "Build Industrial Zone": {"industrial_units": 1},
    "Remove Industrial Unit": {"industrial_units": -1},

    "Add School": {"schools": 1},
    "Add Hospital": {"hospitals": 1},
    "Remove School": {"schools": -1},
    "Remove Hospital": {"hospitals": -1},

    "Add Public Transport Hub": {"transport_hubs": 1},
    "Expand Road Access": {"roads": 1},
    "Remove Road Access": {"roads": -1},

    "Develop Urban Park": {"parks": 1},
    "Create Green Corridor": {"parks": 1},
    "Remove Green Area": {"parks": -1},
}


class DistrictAgentBehavior(AgentBehaviorBase):

    def initialize_agents(
        self,
        config: ScenarioConfig,
        city: CityState,
    ) -> list[DistrictAgent]:
        """Create and initialize district agents."""

        agents = []

        for setup in config.agents:

            personality = deepcopy(PERSONALITY_WEIGHTS[setup.agent_type])

            user_weights = (
                deepcopy(setup.user_criteria_weights)
                if setup.user_criteria_weights is not None
                else {"E": 0.0, "P": 0.0, "A": 0.0, "L": 0.0, "S": 0.0}
            )

            agent = DistrictAgent(
                agent_id=setup.agent_id,
                agent_type=setup.agent_type,
                district_id=setup.district_id,
                personality_weights=personality,
                belief_weights=deepcopy(personality),
                user_criteria_weights=user_weights,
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

        district_cells = [
            city.cells[row][col] for row, col in district.cell_coords
        ]

        total_cells = len(district_cells)

        if total_cells == 0:
            criteria = {"E": 0.0, "P": 0.0, "A": 0.0, "L": 0.0, "S": 0.0}
            district.criteria = criteria
            return criteria

        # Prepare values for criteria calculation
        commercial_intensity = 0.0
        shop_count = 0.0
        main_road_accessibility = 0.0
        road_count = 0.0
        intersection_count = 0.0
        center_distance_sum = 0.0
        industrial_count = 0.0
        green_count = 0.0
        residential_count = 0.0
        school_count = 0.0
        healthcare_count = 0.0
        worship_count = 0.0
        park_count = 0.0

        for cell in district_cells:

            # Land use values
            if cell.land_use == "commercial":
                commercial_intensity += 1.0

            elif cell.land_use in {"mixed_use", "industrial"}:
                commercial_intensity += 0.5

            if cell.land_use == "industrial":
                industrial_count += 1.0

            elif cell.land_use == "residential":
                residential_count += 1.0

            elif cell.land_use == "green":
                green_count += 1.0

            # Feature values
            shop_count += cell.features.get("shops", 0.0)
            road_count += cell.features.get("roads", 0.0)
            intersection_count += cell.features.get("intersections", 0.0)
            center_distance_sum += cell.features.get(
                "distance_to_city_center", 0.0
            )

            distance_to_main_road = cell.features.get(
                "distance_to_main_road", 0.0
            )
            main_road_accessibility += 1.0 / (1.0 + distance_to_main_road)

            school_count += cell.features.get("schools", 0.0)
            healthcare_count += cell.features.get("hospitals", 0.0)
            worship_count += cell.features.get("mosques", 0.0)
            park_count += cell.features.get("parks", 0.0)

        total = float(total_cells)

        # Calculate normalized values
        commercial_ratio = commercial_intensity / total
        shop_density = shop_count / total

        main_road_accessibility /= total

        road_density = road_count / total
        intersection_density = intersection_count / total

        distance_to_center = center_distance_sum / total
        center_accessibility = 1.0 / (1.0 + distance_to_center)

        industrial_exposure = industrial_count / total
        green_coverage = green_count / total
        residential_ratio = residential_count / total

        school_access = school_count / total
        healthcare_access = healthcare_count / total
        worship_place_access = worship_count / total
        commercial_access = shop_density
        park_access = park_count / total

        service_availability = (
            school_access
            + healthcare_access
            + worship_place_access
            + commercial_access
            + park_access
        )

        main_road_exposure = road_density

        pollution_level = (
            main_road_exposure + industrial_exposure - green_coverage
        )

        economic_value = (
            commercial_ratio + shop_density + main_road_accessibility
        )

        accessibility = (
            road_density + intersection_density + center_accessibility
        )

        livability = (
            green_coverage
            + residential_ratio
            + service_availability
            - pollution_level
        )

        criteria = {
            "E": economic_value,
            "P": pollution_level,
            "A": accessibility,
            "L": livability,
            "S": service_availability,
        }

        district.criteria = criteria

        return criteria

    def compute_local_performance(
        self,
        agent: DistrictAgent,
        criteria: dict[str, float],
        config: ScenarioConfig,
    ) -> float:
        """Calculate local performance using blended weights."""

        alpha = config.alpha

        final_weights = {}

        for criterion in ["E", "P", "A", "L", "S"]:
            final_weights[criterion] = (
                alpha * agent.belief_weights[criterion]
                + (1 - alpha) * agent.user_criteria_weights[criterion]
            )

        performance = (
            final_weights["E"] * criteria["E"]
            - final_weights["P"] * criteria["P"]
            + final_weights["A"] * criteria["A"]
            + final_weights["L"] * criteria["L"]
            + final_weights["S"] * criteria["S"]
        )

        return performance

    @staticmethod
    def _spread(changes: dict, n_cells: int) -> dict:
        """Make an action add ONE unit in total, spread over its cells.

        Without this, a multi-cell action adds the full change to every
        target cell, so bigger actions always look better.
        """

        return {name: value / n_cells for name, value in changes.items()}

    def get_feasible_actions(
        self,
        district: District,
        city: CityState,
    ) -> list[ActionChoice]:
        """Generate feasible actions for a district."""

        district_cells = [
            city.cells[row][col] for row, col in district.cell_coords
        ]

        feasible_actions = []

        # Single-cell actions
        for cell in district_cells:

            cell_coord = (cell.row, cell.col)

            # Add Shop
            feasible_actions.append(
                ActionChoice(
                    action_name="Add Shop",
                    target_cells=[cell_coord],
                    feature_changes={"shops": 1},
                )
            )

            # Remove actions
            remove_actions = [
                ("Remove Shop", "shops"),
                ("Remove Residential Building", "buildings"),
                ("Remove Industrial Unit", "industrial_units"),
                ("Remove School", "schools"),
                ("Remove Hospital", "hospitals"),
                ("Remove Road Access", "roads"),
                ("Remove Green Area", "parks"),
            ]

            for action_name, feature_name in remove_actions:

                if cell.features.get(feature_name, 0.0) > 0:

                    feasible_actions.append(
                        ActionChoice(
                            action_name=action_name,
                            target_cells=[cell_coord],
                            feature_changes={feature_name: -1},
                        )
                    )

        # Multi-cell actions
        multi_cell_actions = [
            ("Add Residential Building", 1, 3, {"buildings": 1}),
            ("Build Industrial Zone", 4, 6, {"industrial_units": 1}),
            ("Add School", 2, 3, {"schools": 1}),
            ("Add Hospital", 3, 5, {"hospitals": 1}),
            ("Add Public Transport Hub", 1, 2, {"transport_hubs": 1}),
            ("Expand Road Access", 2, 3, {"roads": 1}),
            ("Develop Urban Park", 3, 6, {"parks": 1}),
        ]

        for action_name, min_size, max_size, changes in multi_cell_actions:

            for size in range(min_size, max_size + 1):

                if len(district_cells) < size:
                    continue

                groups = self._limited_combinations(district_cells, size)

                for group in groups:

                    target_cells = [(item.row, item.col) for item in group]

                    feasible_actions.append(
                        ActionChoice(
                            action_name=action_name,
                            target_cells=target_cells,
                            # One total unit spread across the cells
                            feature_changes=self._spread(
                                changes, len(target_cells)
                            ),
                        )
                    )

        # Build Commercial Center
        for size in range(3, 6):

            for cell in district_cells:

                adjacent_cells = self._get_adjacent_cells(
                    cell, district_cells
                )

                if len(adjacent_cells) < size - 1:
                    continue

                groups = self._limited_combinations(
                    adjacent_cells, size - 1
                )

                for group in groups:

                    target_cells = [
                        (item.row, item.col) for item in [cell, *group]
                    ]

                    feasible_actions.append(
                        ActionChoice(
                            action_name="Build Commercial Center",
                            target_cells=target_cells,
                            # One total shop distributed across the cells
                            feature_changes=self._spread(
                                {"shops": 1}, len(target_cells)
                            ),
                        )
                    )

        # Create Green Corridor
        park_cells = [
            cell
            for cell in district_cells
            if cell.features.get("parks", 0.0) > 0
        ]

        for park1, park2 in combinations(park_cells, 2):

            path = self._find_green_corridor_path(
                park1, park2, district_cells
            )

            if path is not None:

                feasible_actions.append(
                    ActionChoice(
                        action_name="Create Green Corridor",
                        target_cells=[(cell.row, cell.col) for cell in path],
                        # One total park unit spread across the path
                        feature_changes=self._spread({"parks": 1}, len(path)),
                    )
                )

        return feasible_actions

    def _limited_combinations(self, cells, size):
        """Return a limited number of cell groups."""

        return islice(
            combinations(cells, size),
            MAX_TARGET_GROUPS_PER_SIZE,
        )

    def _get_adjacent_cells(self, cell, district_cells):
        """Return directly adjacent district cells."""

        adjacent_cells = []

        for other_cell in district_cells:

            if other_cell == cell:
                continue

            row_difference = abs(cell.row - other_cell.row)
            col_difference = abs(cell.col - other_cell.col)

            if row_difference + col_difference == 1:
                adjacent_cells.append(other_cell)

        return adjacent_cells

    def _find_green_corridor_path(self, start_cell, end_cell, district_cells):
        """Find a simple path between two green areas."""

        path = []

        row = start_cell.row
        col = start_cell.col

        while row != end_cell.row:

            row += 1 if end_cell.row > row else -1

            next_cell = next(
                (
                    cell
                    for cell in district_cells
                    if cell.row == row and cell.col == col
                ),
                None,
            )

            if next_cell is None:
                return None

            if next_cell != end_cell:
                path.append(next_cell)

        while col != end_cell.col:

            col += 1 if end_cell.col > col else -1

            next_cell = next(
                (
                    cell
                    for cell in district_cells
                    if cell.row == row and cell.col == col
                ),
                None,
            )

            if next_cell is None:
                return None

            if next_cell != end_cell:
                path.append(next_cell)

        if 2 <= len(path) <= 4:
            return path

        return None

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
        """Select the action with the highest positive improvement.

        Actions with (almost) equal improvement are tied, and one of
        them is picked at random so the first action in the list does
        not always win.
        """

        candidates = []
        best_improvement = 0.0

        for action in feasible_actions:

            temporary_city = deepcopy(city)

            temporary_city = environment.apply_cell_changes(
                temporary_city,
                action.target_cells,
                action.feature_changes,
            )

            temporary_district = next(
                district_item
                for district_item in temporary_city.districts
                if district_item.district_id == district.district_id
            )

            new_criteria = self.compute_urban_criteria(
                temporary_district,
                temporary_city,
            )

            new_performance = self.compute_local_performance(
                agent,
                new_criteria,
                config,
            )

            improvement = new_performance - current_performance

            if improvement > best_improvement + EPS:
                best_improvement = improvement
                candidates = [action]

            elif (
                improvement > EPS
                and abs(improvement - best_improvement) <= EPS
            ):
                candidates.append(action)

        if not candidates:
            return None

        return random.choice(candidates)
