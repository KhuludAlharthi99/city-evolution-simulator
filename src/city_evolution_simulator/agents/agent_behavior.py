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
    Cell,
)


PERSONALITY_WEIGHTS = {
    "economic_growth":
        {"E": .55, "P": .05, "A": .20, "L": .05, "S": .15},

    "residential_wellbeing":
        {"E": .05, "P": .15, "A": .10, "L": .55, "S": .15},

    "mobility_oriented":
        {"E": .10, "P": .05, "A": .60, "L": .10, "S": .15},

    "green":
        {"E": .05, "P": .55, "A": .05, "L": .30, "S": .05},

    "industrial_productivity":
        {"E": .65, "P": .00, "A": .25, "L": .00, "S": .10},
}


ACTIONS = {
    "Add Shop":
        ({"shops": 1, "commercial_facilities": 1}, 1),

    "Remove Shop":
        ({"shops": -1, "commercial_facilities": -1}, 1),

    "Add Residential Building":
        ({"buildings": 1, "residential_buildings": 1}, 1),

    "Remove Residential Building":
        ({"buildings": -1, "residential_buildings": -1}, 1),

    "Build Commercial Center":
        ({"commercial_facilities": 1}, 1),

    "Build Industrial Facility":
        ({"buildings": 1, "industrial_facilities": 1}, 1),

    "Remove Industrial Facility":
        ({"buildings": -1, "industrial_facilities": -1}, 1),

    "Add School":
        ({"schools": 1}, 1),

    "Remove School":
        ({"schools": -1}, 1),

    "Add Hospital":
        ({"hospitals": 1}, 1),

    "Remove Hospital":
        ({"hospitals": -1}, 1),

    "Expand Road Access":
        ({"roads": 1}, 1),

    "Remove Road Access":
        ({"roads": -1}, 1),

    "Develop Urban Park":
        ({"parks": 1, "green_features": 1}, 1),

    "Remove Green Area":
        ({"parks": -1, "green_features": -1}, 1),
}


class DistrictAgentBehavior(AgentBehaviorBase):

    def initialize_agents(
        self,
        config: ScenarioConfig,
        city: CityState,
    ) -> list[DistrictAgent]:

        agents = []

        for setup in config.agents:
            weights = PERSONALITY_WEIGHTS[setup.agent_type]

            agents.append(
                DistrictAgent(
                    agent_id=setup.agent_id,
                    agent_type=setup.agent_type,
                    district_id=setup.district_id,
                    personality_weights=weights.copy(),
                    belief_weights=weights.copy(),
                    user_criteria_weights=setup.user_criteria_weights.copy(),
                    influence_rate=setup.influence_rate,
                    resistance_rate=setup.resistance_rate,
                    neighbor_ids=setup.neighbor_ids.copy(),
                )
            )

        return agents


    def compute_urban_criteria(
        self,
        district: District,
        city: CityState,
    ) -> dict[str, float]:

        cells = [
            city.cells[r][c]
            for r, c in district.cell_coords
        ]

        n = len(cells)

        if not n:
            return {
                "E": 0.0,
                "P": 0.0,
                "A": 0.0,
                "L": 0.0,
                "S": 0.0,
            }

        land_ratio = lambda land: (
            sum(c.land_use == land for c in cells) / n
        )

        feature_avg = lambda name: (
            sum(c.features.get(name, 0.0) for c in cells) / n
        )

        commercial = land_ratio("commercial")
        residential = land_ratio("residential")
        industrial = land_ratio("industrial")
        green = land_ratio("green")

        shops = feature_avg("shops")

        road_coverage = sum(
            1
            for cell in cells
            if cell.features.get("roads", 0) > 0
         ) / n
       
        intersections_raw  = feature_avg("intersections")
        intersections= intersections_raw  / (1 + intersections_raw )

        main_road = sum(
            1 / (
                1
                + c.features.get(
                    "distance_to_main_road",
                    0.0,
                ) / 1000
            )
            for c in cells
        ) / n

        center_distance = feature_avg(
            "distance_to_city_center"
        ) / 1000

        center_access = 1 / (
            1 + center_distance
        )

        

        E = commercial + industrial + shops + main_road

        A = (
            road_coverage
            + intersections
            + center_access
        )

        P = (
            main_road
            + industrial
            - green
        )

        S = sum(
            feature_avg(feature)
            for feature in [
                "schools",
                "hospitals",
                "mosques",
                "shops",
                "parks",
            ]
        )

        L = (
            green
            + residential
            + S
            
        )

        district.criteria = {
            "E": E,
            "P": P,
            "A": A,
            "L": L,
            "S": S,
        }

        return district.criteria


    def compute_local_performance(
        self,
        agent: DistrictAgent,
        criteria: dict[str, float],
        config: ScenarioConfig,
    ) -> float:

        weights = {
            key:
                config.alpha * agent.personality_weights[key]
                + (1 - config.alpha)
                * agent.user_criteria_weights[key]

            for key in ["E", "P", "A", "L", "S"]
        }

        return (
            weights["E"] * criteria["E"]
            - weights["P"] * criteria["P"]
            + weights["A"] * criteria["A"]
            + weights["L"] * criteria["L"]
            + weights["S"] * criteria["S"]
        )


    def select_action(
        self,
        agent: DistrictAgent,
        district: District,
        city: CityState,
        current_performance: float,
        config: ScenarioConfig,
        environment: CityEnvironmentBase,
    ) -> Optional[ActionChoice]:

        cells = [
            city.cells[r][c]
            for r, c in district.cell_coords
        ]

        if not cells:
            return None

        best_action = None
        best_performance = current_performance

        for name, (changes, size) in ACTIONS.items():

            feature = next(iter(changes))
            change = changes[feature]

            if change < 0:
                valid = [
                    c for c in cells
                    if c.features.get(feature, 0.0) > 0
                ]

                if not valid:
                    continue

                start = max(
                    valid,
                    key=lambda c:
                        c.features.get(feature, 0.0),
                )

            else:
                start = min(
                    cells,
                    key=lambda c:
                        c.features.get(feature, 0.0),
                )

            targets = self._connected_cells(
                start,
                cells,
                size,
            )

            if len(targets) < size:
                continue

            action = ActionChoice(
                action_name=name,
                target_cells=[
                    (c.row, c.col)
                    for c in targets
                ],
                feature_changes=changes.copy(),
            )

            temp_city = deepcopy(city)

            environment.apply_cell_changes(
                temp_city,
                action.target_cells,
                action.feature_changes,
            )

            temp_district = next(
                d for d in temp_city.districts
                if d.district_id == district.district_id
            )

            criteria = self.compute_urban_criteria(
                temp_district,
                temp_city,
            )

            performance = self.compute_local_performance(
                agent,
                criteria,
                config,
            )

            if performance > best_performance:
                best_performance = performance
                best_action = action

        return best_action


    def _connected_cells(
        self,
        start: Cell,
        cells: list[Cell],
        size: int,
    ) -> list[Cell]:

        selected = [start]

        while len(selected) < size:

            candidates = [
                cell
                for cell in cells
                if cell not in selected
                and any(
                    abs(cell.row - chosen.row)
                    + abs(cell.col - chosen.col)
                    == 1
                    for chosen in selected
                )
            ]

            if not candidates:
                break

            selected.append(candidates[0])

        return selected

   