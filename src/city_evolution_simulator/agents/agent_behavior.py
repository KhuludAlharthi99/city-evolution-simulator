"""
Agent Behavior Processing module.

Responsibilities:
- initialize district agents
- calculate district urban criteria:
    E = Economic Value
    P = Pollution
    A = Accessibility
    L = Livability
    S = Services
- calculate Local Performance
- choose the action that gives the highest
  positive Local Performance improvement
- choose one target cell for the selected action

Important design:
- One action affects ONE cell only.
- Agent Behavior decides:
      action name + target cell
- City Environment decides:
      what physical feature the action changes
"""


import random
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

from .urban_criteria import (
    calculate_economic_value,
    calculate_pollution,
    calculate_accessibility,
    calculate_livability,
    calculate_services,
)


# =========================================================
# AGENT PERSONALITY WEIGHTS
# =========================================================

PERSONALITY_WEIGHTS = {
    "economic_growth": {
        "E": 0.50,
        "P": 0.15,
        "A": 0.15,
        "L": 0.05,
        "S": 0.15,
    },

    "residential_wellbeing": {
        "E": 0.05,
        "P": 0.10,
        "A": 0.10,
        "L": 0.60,
        "S": 0.15,
    },

    "mobility_oriented": {
        "E": 0.005,
        "P": 0.00,
        "A": 0.985,
        "L": 0.005,
        "S": 0.005,
    },

    "green": {
        "E": 0.05,
        "P": 0.55,
        "A": 0.05,
        "L": 0.30,
        "S": 0.05,
    },

      
    "industrial_productivity": {
        "E": 0.70,
        "P": 0.00,
        "A": 0.20,
        "L": 0.00,
        "S": 0.10,
    },
}


# =========================================================
# ACTION BANK
# =========================================================

ACTION_BANK = [
    # Commercial
    "Add Shop",
    "Build Commercial Center",
    "Remove Shop",

    # Residential
    "Add Residential Building",
    "Remove Residential Building",

    # Industrial
    "Build Industrial Zone",
    "Remove Industrial Unit",

    # Services
    "Add School",
    "Add Hospital",
    "Remove School",
    "Remove Hospital",

    # Accessibility
    "Add Public Transport Hub",
    "Expand Road Access",
    "Remove Road Access",

    # Environmental / Green
    "Develop Urban Park",
    "Create Green Corridor",
    "Remove Green Area",
]


# =========================================================
# ACTION -> TARGET FEATURE
# =========================================================
# Used only to decide WHERE an action should be applied.
# Environment decides WHAT physical features the action changes.

ACTION_TARGET_FEATURE = {
    "Add Shop": "shops",
    "Build Commercial Center": "commercial_buildings",
    "Remove Shop": "shops",

    "Add Residential Building": "residential_buildings",
    "Remove Residential Building": "residential_buildings",

    "Build Industrial Zone": "industrial_units",
    "Remove Industrial Unit": "industrial_units",

    "Add School": "schools",
    "Add Hospital": "hospitals",
    "Remove School": "schools",
    "Remove Hospital": "hospitals",

    "Add Public Transport Hub": "transport_hubs",
    "Expand Road Access": "roads",
    "Remove Road Access": "roads",

    "Develop Urban Park": "parks",
    "Create Green Corridor": "green_corridors",
}


# =========================================================
# ACTION -> TARGET LAND-USE TYPE
# =========================================================
# Used only for land-use addition actions.
# These actions try to expand an existing cluster by
# targeting a non-matching cell next to the same land-use.

ACTION_TARGET_LAND_USE = {
    "Add Shop": "commercial",
    "Build Commercial Center": "commercial",

    "Add Residential Building": "residential",

    "Build Industrial Zone": "industrial",

    "Develop Urban Park": "green",
    "Create Green Corridor": "green",
}


REMOVAL_ACTIONS = {
    "Remove Shop",
    "Remove Residential Building",
    "Remove Industrial Unit",
    "Remove School",
    "Remove Hospital",
    "Remove Road Access",
    "Remove Green Area",
}


# Easy switch for testing the saturation function.
USE_SATURATION = True

# Numerical tolerance when comparing improvements.
EPS = 1e-9


# =========================================================
# DISTRICT AGENT BEHAVIOR
# =========================================================

class DistrictAgentBehavior(AgentBehaviorBase):

    # =====================================================
    # INITIALIZE AGENTS
    # =====================================================

    def initialize_agents(
        self,
        config: ScenarioConfig,
        city: CityState,
    ) -> list[DistrictAgent]:

        """
        Create district agents using predefined personality weights.

        belief_weights initially equal personality_weights because
        Cultural Evolution has not happened yet.
        """

        agents = []

        for setup in config.agents:
            personality = deepcopy(
                PERSONALITY_WEIGHTS[setup.agent_type]
            )

            if setup.user_criteria_weights is not None:
                user_weights = deepcopy(
                    setup.user_criteria_weights
                )
            else:
                user_weights = {
                    "E": 0.0,
                    "P": 0.0,
                    "A": 0.0,
                    "L": 0.0,
                    "S": 0.0,
                }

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


    # =====================================================
    # COMPUTE URBAN CRITERIA
    # =====================================================

    def compute_urban_criteria(
        self,
        district: District,
        city: CityState,
    ) -> dict[str, float]:

        """
        Compute district-level E, P, A, L and S.

        Environment provides raw cell features.
        Agent Behavior aggregates them for the district.
        urban_criteria.py performs the final formulas.
        """

        district_cells = [
            city.cells[row][col]
            for row, col in district.cell_coords
        ]

        total_cells = len(district_cells)

        if total_cells == 0:
            criteria = {
                "E": 0.0,
                "P": 0.0,
                "A": 0.0,
                "L": 0.0,
                "S": 0.0,
            }

            district.criteria = criteria
            return criteria


        # -------------------------------------------------
        # RAW FEATURE COUNTERS
        # -------------------------------------------------

        # Economic
        shop_count = 0.0
        commercial_building_count = 0.0
        office_count = 0.0
        industrial_count = 0.0

        # Residential
        residential_count = 0.0

        # Services
        school_count = 0.0
        hospital_count = 0.0
        worship_count = 0.0
        commercial_amenities_count = 0.0

        # Accessibility
        road_count = 0.0
        transport_hub_count = 0.0

        # Green 
        park_count = 0.0
        green_area_count = 0.0
        green_corridor_count = 0.0

        # Distances
        main_road_accessibility_sum = 0.0
        main_road_distance_count = 0

        center_distance_sum = 0.0
        center_distance_count = 0


        # -------------------------------------------------
        # READ FEATURES FROM EACH CELL
        # -------------------------------------------------

        for cell in district_cells:
            features = cell.features

            # Economic
            shop_count += features.get("shops", 0.0)
            commercial_building_count += features.get(
                "commercial_buildings",
                0.0,
            )
            office_count += features.get("offices", 0.0)
            industrial_count += features.get(
                "industrial_units",
                0.0,
            )

            # Residential
            residential_count += features.get(
                "residential_buildings",
                0.0,
            )

            # Services
            school_count += features.get("schools", 0.0)
            hospital_count += features.get("hospitals", 0.0)
            worship_count += features.get(
                "worship_places",
                0.0,
            )
            commercial_amenities_count += features.get(
                "commercial_amenities",
                0.0,
            )

            # Accessibility
            road_count += features.get("roads", 0.0)
            transport_hub_count += features.get(
                "transport_hubs",
                0.0,
            )

            # Green 
            park_count += features.get("parks", 0.0)
            green_area_count += features.get(
                "green_areas",
                0.0,
            )
            green_corridor_count += features.get(
                "green_corridors",
                0.0,
            )

            # ---------------------------------------------
            # MAIN ROAD ACCESSIBILITY
            # ---------------------------------------------

            main_road_distance = features.get(
                "distance_to_main_road"
            )

            if main_road_distance is not None:
                main_road_distance_km = (
                    main_road_distance / 1000.0
                )

                main_road_accessibility_sum += (
                    1.0
                    / (1.0 + main_road_distance_km)
                )

                main_road_distance_count += 1


            # ---------------------------------------------
            # CITY CENTER DISTANCE
            # ---------------------------------------------

            center_distance = features.get(
                "distance_to_city_center"
            )

            if center_distance is not None:
                center_distance_sum += center_distance
                center_distance_count += 1


        total = float(total_cells)


        # -------------------------------------------------
        # DISTANCE-BASED ACCESSIBILITY VALUES
        # -------------------------------------------------

        if main_road_distance_count > 0:
            main_road_accessibility = (
                main_road_accessibility_sum
                / main_road_distance_count
            )
        else:
            main_road_accessibility = 0.0


        if center_distance_count > 0:
            average_center_distance = (
                center_distance_sum
                / center_distance_count
            )

            average_center_distance_km = (
                average_center_distance / 1000.0
            )

            center_accessibility = (
                1.0
                / (1.0 + average_center_distance_km)
            )
        else:
            center_accessibility = 0.0


        # -------------------------------------------------
        # CALCULATE E / P / A / L / S
        # -------------------------------------------------

        economic_value = calculate_economic_value(
            shop_count=shop_count,
            commercial_building_count=commercial_building_count,
            office_count=office_count,
            industrial_count=industrial_count,
            total=total,
            use_saturation=USE_SATURATION,
        )

        pollution_level = calculate_pollution(
            road_count=road_count,
            industrial_count=industrial_count,
            park_count=park_count,
            green_area_count=green_area_count,
            green_corridor_count=green_corridor_count,
            total=total,
            use_saturation=USE_SATURATION,
        )

        accessibility = calculate_accessibility(
            road_count=road_count,
            transport_hub_count=transport_hub_count,
            total=total,
            center_accessibility=center_accessibility,
            use_saturation=USE_SATURATION,
        )

        livability = calculate_livability(
            residential_count=residential_count,
            total=total,
            use_saturation=USE_SATURATION,
        )

        service_availability = calculate_services(
            school_count=school_count,
            hospital_count=hospital_count,
            worship_count=worship_count,
            commercial_amenities_count=commercial_amenities_count,
            total=total,
            use_saturation=USE_SATURATION,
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


    # =====================================================
    # COMPUTE LOCAL PERFORMANCE
    # =====================================================

    def compute_local_performance(
        self,
        agent: DistrictAgent,
        criteria: dict[str, float],
        config: ScenarioConfig,
    ) -> float:

        """
        Calculate Local Performance.

        Final weights combine:
        - current agent personality weights
        - user criteria weights

        alpha = 1 -> only agent personality matters
        alpha = 0 -> only user weights matter
        """

        alpha = config.alpha

        final_weights = {}

        for criterion in ["E", "P", "A", "L", "S"]:
            final_weights[criterion] = (
                alpha
                * agent.personality_weights[criterion]
                +
                (1 - alpha)
                * agent.user_criteria_weights[criterion]
            )

        performance = (
            final_weights["E"] * criteria["E"]
            - final_weights["P"] * criteria["P"]
            + final_weights["A"] * criteria["A"]
            + final_weights["L"] * criteria["L"]
            + final_weights["S"] * criteria["S"]
        )

        return performance
    
        

    # =====================================================
    # SELECT TARGET CELL
    # =====================================================

    def _count_same_land_use_neighbors(
        self,
        cell,
        city: CityState,
        target_land_use: str,
    ) -> int:

        """
        Count direct neighbors (up, down, left, right)
        that are already classified as target_land_use.
        """

        count = 0

        neighbor_coords = [
            (cell.row - 1, cell.col),
            (cell.row + 1, cell.col),
            (cell.row, cell.col - 1),
            (cell.row, cell.col + 1),
        ]

        for row, col in neighbor_coords:

            if (
                0 <= row < city.rows
                and 0 <= col < city.cols
            ):
                neighbor = city.cells[row][col]

                if neighbor.land_use == target_land_use:
                    count += 1

        return count


    def _select_target_cell(
        self,
        action_name: str,
        district: District,
        city: CityState,
    ):

        """
        Select ONE target cell.

        Land-use addition actions:
            first try to expand an existing land-use cluster
            by choosing a non-matching cell next to an already
            classified cell of the same target land-use.

            If several candidates exist, prefer the cell that
            touches the largest number of same-type neighbors.

            If there is still a tie, use the old rule:
            choose the cell with the lowest amount of the
            target feature.

            If no adjacent candidate exists, fall back to the
            old addition rule.

        Other addition actions:
            choose the cell with the lowest amount
            of the target feature.

        Removal:
            choose the cell with the highest amount
            of the target feature.
        """

        cells = [
            city.cells[row][col]
            for row, col in district.cell_coords
        ]

        if not cells:
            return None


        # -------------------------------------------------
        # SPECIAL CASE: REMOVE GREEN AREA
        # -------------------------------------------------

        if action_name == "Remove Green Area":
            valid_cells = [
                cell
                for cell in cells
                if (
                    cell.features.get("parks", 0.0)
                    + cell.features.get("green_areas", 0.0)
                    + cell.features.get("green_corridors", 0.0)
                ) > 0.0
            ]

            if not valid_cells:
                return None

            return max(
                valid_cells,
                key=lambda cell: (
                    cell.features.get("parks", 0.0)
                    + cell.features.get("green_areas", 0.0)
                    + cell.features.get("green_corridors", 0.0)
                ),
            )


        # -------------------------------------------------
        # GET TARGET FEATURE
        # -------------------------------------------------

        feature_name = ACTION_TARGET_FEATURE.get(
            action_name
        )

        if feature_name is None:
            return None


        # -------------------------------------------------
        # REMOVE ACTION
        # -------------------------------------------------

        if action_name in REMOVAL_ACTIONS:
            valid_cells = [
                cell
                for cell in cells
                if cell.features.get(
                    feature_name,
                    0.0,
                ) > 0.0
            ]

            if not valid_cells:
                return None

            return max(
                valid_cells,
                key=lambda cell: cell.features.get(
                    feature_name,
                    0.0,
                ),
            )


        # -------------------------------------------------
        # LAND-USE ADD ACTION
        # -------------------------------------------------

        target_land_use = ACTION_TARGET_LAND_USE.get(
            action_name
        )

        if target_land_use is not None:

            adjacent_candidates = []

            for cell in cells:

                # Do not add the action to a cell that is
                # already classified as the target land-use.
                if cell.land_use == target_land_use:
                    continue

                neighbor_count = (
                    self._count_same_land_use_neighbors(
                        cell,
                        city,
                        target_land_use,
                    )
                )

                if neighbor_count > 0:
                    adjacent_candidates.append(
                        (cell, neighbor_count)
                    )

            if adjacent_candidates:

                max_neighbors = max(
                    neighbor_count
                    for _, neighbor_count
                    in adjacent_candidates
                )

                best_candidates = [
                    cell
                    for cell, neighbor_count
                    in adjacent_candidates
                    if neighbor_count == max_neighbors
                ]

                # Tie-break using the old targeting rule.
                return min(
                    best_candidates,
                    key=lambda cell: cell.features.get(
                        feature_name,
                        0.0,
                    ),
                )


        # -------------------------------------------------
        # ADD ACTION FALLBACK / NON-LAND-USE ACTION
        # -------------------------------------------------

        return min(
            cells,
            key=lambda cell: cell.features.get(
                feature_name,
                0.0,
            ),
        )


    # =====================================================
    # SELECT ACTION
    # =====================================================

    def select_action(
        self,
        agent: DistrictAgent,
        district: District,
        city: CityState,
        current_performance: float,
        config: ScenarioConfig,
        environment: CityEnvironmentBase,
    ) -> Optional[ActionChoice]:

        """
        Test every available action on a copied city and return
        the action with the highest positive Local Performance
        improvement.

        The real city is not changed here.
        """

        best_improvement = 0.0
        best_actions = []
        


        for action_name in ACTION_BANK:

            # Select one suitable target.
            target_cell = self._select_target_cell(
                action_name,
                district,
                city,
            )

            if target_cell is None:
                continue

            target_coord = (
                target_cell.row,
                target_cell.col,
            )


            # Test the action on a copy.
            temporary_city = deepcopy(city)

            environment.apply_action(
                temporary_city,
                action_name,
                [target_coord],
            )


            # Find the same district inside the copied city.
            temporary_district = next(
                (
                    district_item
                    for district_item
                    in temporary_city.districts
                    if (
                        district_item.district_id
                        == district.district_id
                    )
                ),
                None,
            )

            if temporary_district is None:
                continue


            # Recalculate criteria and Local Performance.
            new_criteria = self.compute_urban_criteria(
                temporary_district,
                temporary_city,
            )

            new_performance = self.compute_local_performance(
                agent,
                new_criteria,
                config,
            )

            improvement = (
                new_performance
                - current_performance
            )
           # if agent.agent_id == 0:
           #   print("\n------------------------------")
            #  print("Action:", action_name)
             # print("Current criteria:", district.criteria)
              #print("New criteria:", new_criteria)
              #print("Current performance:", current_performance)
              #print("New performance:", new_performance)
              #print("Improvement:", improvement)


            # New strictly better action.
            if improvement > best_improvement + EPS:
                best_improvement = improvement

                best_actions = [
                    ActionChoice(
                        action_name=action_name,
                        target_cells=[target_coord],
                        feature_changes={},
                    )
                ]


            # Same best improvement within floating-point tolerance.
            elif (
                improvement > EPS
                and abs(
                    improvement - best_improvement
                ) <= EPS
            ):
                best_actions.append(
                    ActionChoice(
                        action_name=action_name,
                        target_cells=[target_coord],
                        feature_changes={},
                    )
                )


        if not best_actions:
            return None

        return random.choice(
            best_actions
        )