from copy import deepcopy

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    AgentSetup,
    SimulationState,
)

from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents.agent_behavior import DistrictAgentBehavior
from city_evolution_simulator.visualization import CityVisualization


# =========================================================
# TEST SETTINGS
# =========================================================

MAP_PATH = "data/test_map.osm"

ROUNDS = 5

AGENT_TYPES = [
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
]

USER_WEIGHTS = {
    "E": 0.20,
    "P": 0.20,
    "A": 0.20,
    "L": 0.20,
    "S": 0.20,
}


# =========================================================
# FIND DISTRICT NEIGHBORS
# =========================================================

def find_neighbors(city):

    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    rows = city.rows
    cols = city.cols

    for r in range(rows):
        for c in range(cols):

            current_district = city.cells[r][c].district_id

            # Right neighbor
            if c + 1 < cols:

                other_district = city.cells[r][c + 1].district_id

                if current_district != other_district:
                    neighbors[current_district].add(other_district)
                    neighbors[other_district].add(current_district)

            # Bottom neighbor
            if r + 1 < rows:

                other_district = city.cells[r + 1][c].district_id

                if current_district != other_district:
                    neighbors[current_district].add(other_district)
                    neighbors[other_district].add(current_district)

    return {
        district_id: sorted(list(values))
        for district_id, values in neighbors.items()
    }


# =========================================================
# RESULT HELPER
# =========================================================

def get_result(results, *possible_keys):

    for key in possible_keys:

        if key in results:
            return results[key]

    return "Not available"


# =========================================================
# MAIN
# =========================================================

def main():

    print("\n========== STARTING SIMULATION TEST ==========\n")

    # -----------------------------------------------------
    # 1. CREATE MODULES
    # -----------------------------------------------------

    environment = CityEnvironment()

    agent_behavior = DistrictAgentBehavior()

    visualization = CityVisualization(
        output_dir="outputs/integration_test"
    )


    # -----------------------------------------------------
    # 2. INITIAL CITY CONFIG
    # -----------------------------------------------------

    initial_config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=ROUNDS,

        # Use only agent personality
        alpha=1.0,

        random_seed=42,
        agents=[],
    )


    # -----------------------------------------------------
    # 3. GENERATE CITY
    # -----------------------------------------------------

    print("Generating city...")

    city = environment.generate(initial_config)

    print("City generated.")
    print("District count:", len(city.districts))


    # -----------------------------------------------------
    # 4. FIND DISTRICT NEIGHBORS
    # -----------------------------------------------------

    district_neighbors = find_neighbors(city)

    print("\nDistrict neighbors:")

    for district_id, neighbors in district_neighbors.items():

        print(
            f"District {district_id}: {neighbors}"
        )


    # -----------------------------------------------------
    # 5. CREATE AGENT SETUPS
    # -----------------------------------------------------

    agent_setups = []

    for i in range(5):

        agent_setups.append(
            AgentSetup(
                agent_id=i,
                agent_type=AGENT_TYPES[i],
                district_id=i,
                neighbor_ids=district_neighbors[i],

                # Not used because culture is disabled
                influence_rate=0.5,
                resistance_rate=0.5,

                user_criteria_weights=USER_WEIGHTS.copy(),
            )
        )


    # -----------------------------------------------------
    # 6. FINAL CONFIG
    # -----------------------------------------------------

    config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=ROUNDS,

        # 100% personality
        alpha=1.0,

        random_seed=42,
        agents=agent_setups,
    )


    # -----------------------------------------------------
    # 7. INITIALIZE AGENTS
    # -----------------------------------------------------

    agents = agent_behavior.initialize_agents(
        config,
        city,
    )

    print("\nAgents:")

    for agent in agents:

        print(
            f"Agent {agent.agent_id}: "
            f"{agent.agent_type} "
            f"-> District {agent.district_id}"
        )


    # -----------------------------------------------------
    # 8. SAVE INITIAL STATE
    # -----------------------------------------------------

    history = [
        SimulationState(
            city=deepcopy(city),
            agents=deepcopy(agents),
            step=0,
        )
    ]


    # =====================================================
    # SIMULATION LOOP
    # =====================================================

    for step in range(1, ROUNDS + 1):

        print(
            f"\n========== ROUND {step} =========="
        )

        chosen_actions = []


        # -------------------------------------------------
        # EACH AGENT SELECTS ACTION
        # -------------------------------------------------

        for agent in agents:

            district = city.districts[
                agent.district_id
            ]

            # Urban criteria
            criteria = (
                agent_behavior.compute_urban_criteria(
                    district,
                    city,
                )
            )

            # Current LP
            current_performance = (
                agent_behavior.compute_local_performance(
                    agent,
                    criteria,
                    config,
                )
            )

            # Choose action
            action = agent_behavior.select_action(
                agent,
                district,
                city,
                current_performance,
                config,
                environment,
            )

            agent.initial_action = action
            agent.final_action = action

            chosen_actions.append(
                (
                    agent,
                    action,
                    criteria,
                    current_performance,
                )
            )


        # =================================================
        # CULTURAL EVOLUTION DISABLED
        # =================================================

        # DO NOT CALL:
        #
        # culture.step(agents)
        #
        # Agent personalities remain unchanged.


        # -------------------------------------------------
        # PRINT ACTIONS
        # -------------------------------------------------

        print("\nChosen actions:")

        for (
            agent,
            action,
            criteria,
            performance,
        ) in chosen_actions:

            print(
                f"\nAgent {agent.agent_id} "
                f"({agent.agent_type})"
            )

            print(
                "Criteria:",
                {
                    key: round(value, 4)
                    for key, value in criteria.items()
                }
            )

            print(
                f"Local Performance: "
                f"{performance:.4f}"
            )

            if action is None:

                print("Action: None")

            else:

                print(
                    "Action:",
                    action.action_name,
                )

                print(
                    "Target:",
                    action.target_cells,
                )

                print(
                    "Feature changes:",
                    action.feature_changes,
                )


        # -------------------------------------------------
        # APPLY ACTIONS
        # -------------------------------------------------

        for agent in agents:

            action = agent.final_action

            if action is None:
                continue

            city = environment.apply_cell_changes(
                city,
                action.target_cells,
                action.feature_changes,
            )


        # -------------------------------------------------
        # SAVE STATE
        # -------------------------------------------------

        history.append(
            SimulationState(
                city=deepcopy(city),
                agents=deepcopy(agents),
                step=step,
            )
        )


    # =====================================================
    # VISUALIZATION
    # =====================================================

    print(
        "\n========== GENERATING VISUALIZATION =========="
    )

    results = visualization.render_summary(
        history,
        environment,
    )


    # =====================================================
    # SHOW KEYS RETURNED BY VISUALIZER
    # =====================================================

    print("\nReturned result keys:")

    print(
        list(results.keys())
    )


    # =====================================================
    # RESULTS
    # =====================================================

    print(
        "\n========== RESULTS =========="
    )


    # -----------------------------------------------------
    # MAPS
    # -----------------------------------------------------

    initial_map = get_result(
        results,
        "initial_map",
        "initial_map_path",
    )

    final_map = get_result(
        results,
        "final_map",
        "final_map_path",
    )

    print(
        "\nInitial map:",
        initial_map,
    )

    print(
        "Final map:",
        final_map,
    )


    # -----------------------------------------------------
    # CLUSTERING
    # -----------------------------------------------------

    clustering_before = get_result(
        results,
        "initial_clustering_index"
    )

    clustering_after = get_result(
        results,
        "final_clustering_index"
    )

    print("\nClustering:")

    print(
        "  Before:",
        clustering_before,
    )

    print(
        "  After:",
        clustering_after,
    )


    # -----------------------------------------------------
    # LAND-USE DISTRIBUTION
    # -----------------------------------------------------

    land_use_before = get_result(
        results,
        "initial_land_use_distribution",
        "land_use_distribution_before",
        "land_use_before",
    )

    land_use_after = get_result(
        results,
        "final_land_use_distribution",
        "land_use_distribution_after",
        "land_use_after",
    )

    print(
        "\nLand-use distribution BEFORE:"
    )

    print(
        land_use_before
    )

    print(
        "\nLand-use distribution AFTER:"
    )

    print(
        land_use_after
    )


    # -----------------------------------------------------
    # DIVERSITY / CONVERGENCE
    # -----------------------------------------------------

    diversity_before = get_result(
        results,
        "initial_diversity_convergence",
        "diversity_convergence_before",
        "agent_diversity_before",
    )

    diversity_after = get_result(
        results,
        "final_diversity_convergence",
        "diversity_convergence_after",
        "agent_diversity_after",
    )

    print(
        "\nAgent diversity/convergence BEFORE:"
    )

    print(
        diversity_before
    )

    print(
        "\nAgent diversity/convergence AFTER:"
    )

    print(
        diversity_after
    )


    # =====================================================
    # BASIC CHECKS
    # =====================================================

    assert len(city.districts) == 5

    assert len(agents) == 5

    assert len(history) == ROUNDS + 1


    print(
        "\n========== TEST COMPLETED =========="
    )



if __name__ == "__main__":
    main()