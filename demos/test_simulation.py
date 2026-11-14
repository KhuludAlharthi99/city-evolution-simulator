
from copy import deepcopy
import random
import numpy as np
import os
from collections import Counter
import matplotlib.pyplot as plt

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    AgentSetup,
    SimulationState,
)

from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents.agent_behavior import DistrictAgentBehavior
from city_evolution_simulator.cultural_evolution import (
    BeliefSpaceCulturalEvolution,
)
from city_evolution_simulator.visualization import CityVisualization

DISTRICT_MODE = 15
#MAP_PATH = "data/taif_map.osm" #chose this to test Taif map
MAP_PATH = "data/jeddah_map.osm" #chose this to Test jeddah map
ROUNDS = 30
TEST_SIMULATION_SEED = 50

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


def find_neighbors(city):
    """
    Find which districts physically touch each other.
    """

    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    for r in range(city.rows):
        for c in range(city.cols):

            current = city.cells[r][c].district_id

            # Check right and down only.
            for nr, nc in (
                (r + 1, c),
                (r, c + 1),
            ):
                if nr >= city.rows or nc >= city.cols:
                    continue

                other = city.cells[nr][nc].district_id

                if current != other:
                    neighbors[current].add(other)
                    neighbors[other].add(current)

    return {
        district_id: sorted(ids)
        for district_id, ids in neighbors.items()
    }


def main():

    
    #CREATE MODULES
    

    environment = CityEnvironment()
    agent_behavior = DistrictAgentBehavior()
    culture = BeliefSpaceCulturalEvolution()
    visualization = CityVisualization(
        output_dir= "outputs/integration_test"
    )


    
    
    config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=15,
        grid_cols=15,
        num_districts=DISTRICT_MODE,
        max_iterations=ROUNDS,
        alpha=1,
        random_seed=42,
        agents=[],
    )
    random.seed(TEST_SIMULATION_SEED)
    #np.random.seed(config.random_seed)

    print("\nGenerating city...")

    city = environment.generate(config)

    print(
        f"City generated: "
        f"{city.rows} x {city.cols}"
    )


    
    #FIND REAL DISTRICT NEIGHBORS

    neighbors = find_neighbors(city)

    print("\nDistrict neighbors:")

    for district_id, ids in neighbors.items():
        print(
            f"  District {district_id}: {ids}"
        )


    
    #FIXED AGENT INPUT (economic prioratized - example scenario 1)
    '''
    influence_rates = [
        0.80, #economic_grouth
        0.60, #Residential Wellbeing
        0.70, #Mobility Oriented
        0.50, #green
        0.65, # Industrial Productivity
    ]

    resistance_rates = [
        0.30, ##economic_grouth
        0.50, ##Residential Wellbeing
        0.40, ##Mobility Oriented
        0.60, #green
        0.45, #Industrial Productivity
    ]
    '''
    
    


    ####
    # FIXED AGENT INPUT (green prioratized - example scenario 2)
    
    influence_rates = [
        0.55,  # Economic Growth
        0.60,  # Residential Wellbeing
        0.65,  # Mobility Oriented
        0.85,  # Green  <-- highest influence
        0.60,  # Industrial Productivity
    ]

    resistance_rates = [
        0.50,  # Economic Growth
        0.50,  # Residential Wellbeing
        0.45,  # Mobility Oriented
        0.25,  # Green  <-- lower resistance
        0.50,  # Industrial Productivity
   ]
   

    #######################################################


########## AGENT SETUP FOR DIFFERENT DISTRICT MODES ##########
    if DISTRICT_MODE == 5:
        agent_types = AGENT_TYPES

    elif DISTRICT_MODE == 15:
        agent_types = AGENT_TYPES * 3
        random.shuffle(agent_types)

    config.agents = [
    AgentSetup(
        agent_id=i,
        agent_type=agent_types[i],
        district_id=i,
        neighbor_ids=neighbors[i],
        influence_rate=influence_rates[
            AGENT_TYPES.index(agent_types[i])
        ],
        resistance_rate=resistance_rates[
            AGENT_TYPES.index(agent_types[i])
        ],
        user_criteria_weights=USER_WEIGHTS.copy(),
    )
    for i in range(DISTRICT_MODE)
]    


###################################################
    
    #INITIALIZE AGENTS
    agents = agent_behavior.initialize_agents(
        config,
        city,
    )

    print("\nAgents initialized:")

    for agent in agents:
        print(
            f"  Agent {agent.agent_id}: "
            f"{agent.agent_type} "
            f"-> District {agent.district_id}"
        )


     
    #SAVE INITIAL STATE
    history = [
        SimulationState(
            city=deepcopy(city),
            agents=deepcopy(agents),
            step=0,
        )
    ]



    action_frequency = Counter()
    #RUN SIMULATION

    for step in range(1, ROUNDS + 1):

        print(
            f"\n========== ROUND {step} =========="
        )


        
        # A.INITIAL ACTION SELECTION
       

        for agent in agents:

            district = city.districts[
                agent.district_id
            ]

            criteria = (
                agent_behavior.compute_urban_criteria(
                    district,
                    city,
                )
            )

            performance = (
                agent_behavior.compute_local_performance(
                    agent,
                    criteria,
                    config,
                )
            )

            agent.initial_action = (
                agent_behavior.select_action(
                    agent,
                    district,
                    city,
                    performance,
                    config,
                    environment,
                )
            )

            agent.final_action = (
                agent.initial_action
            )

            action_name = (
                agent.initial_action.action_name
                if agent.initial_action
                else "None"
            )

            print(
                f"Agent {agent.agent_id} "
                f"initial action: {action_name}"
            )


        
        # B.CULTURAL EVOLUTION

       ####for test only #########
       # print("\nPersonality weights BEFORE culture:")

        #for agent in agents:
        #    print(
               # f"Agent {agent.agent_id}: "
              #  f"{agent.personality_weights}"
          #  )
        ###################test end #########

        changed_agents = culture.step(
            agents
        )

        ####for test only #########

       # print("\nPersonality weights AFTER culture:")

        #for agent in agents:
         #   print(
             #   f"Agent {agent.agent_id}: "
              #  f"{agent.personality_weights}"
          #  )

            #########test end########

        print(
            "Agents changed by culture:",
            changed_agents,
        )


        
        # C.CHANGED AGENTS RECONSIDER ACTION
        

        for agent in agents:

            if agent.agent_id not in changed_agents:
                continue

            district = city.districts[
                agent.district_id
            ]

            criteria = (
                agent_behavior.compute_urban_criteria(
                    district,
                    city,
                )
            )

            performance = (
                agent_behavior.compute_local_performance(
                    agent,
                    criteria,
                    config,
                )
            )

            agent.final_action = (
                agent_behavior.select_action(
                    agent,
                    district,
                    city,
                    performance,
                    config,
                    environment,
                )
            )


        
        # D.APPLY FINAL ACTIONS
       

        for agent in agents:

            action = agent.final_action

            if action is None:

                print(
                    f"Agent {agent.agent_id}: "
                    f"no action applied"
                )

                continue

            # Get this agent's district
            district = next(
                district_item
                for district_item in city.districts
                if district_item.district_id == agent.district_id
            )

            # Local Performance BEFORE applying the action
            before_criteria = agent_behavior.compute_urban_criteria(
                district,
                city,
            )

            before_performance = agent_behavior.compute_local_performance(
                agent,
                before_criteria,
                config,
            )

            # Apply the chosen action
            environment.apply_action(
                city,
                action.action_name,
                action.target_cells,
            )

            # Local Performance AFTER applying the action
            after_criteria = agent_behavior.compute_urban_criteria(
                district,
                city,
            )

            after_performance = agent_behavior.compute_local_performance(
                agent,
                after_criteria,
                config,
            )

            actual_improvement = (
                after_performance
                - before_performance
            )

            # Make sure the applied action actually improved LP
            assert actual_improvement > 0, (
                f"ERROR: Agent {agent.agent_id} applied "
                f"{action.action_name}, but Local Performance "
                f"did not improve. "
                f"Improvement = {actual_improvement}"
            )

            # Count the action only after it passes the check
            action_frequency[action.action_name] += 1

            print(
                f"Agent {agent.agent_id} applied: "
                f"{action.action_name} "
                f"at {action.target_cells} | "
                f"Improvement = {actual_improvement:.6f}"
            )


        
        # E.SAVE ROUND
        

        history.append(
            SimulationState(
                city=deepcopy(city),
                agents=deepcopy(agents),
                step=step,
            )
        )

   ###end of simulation loop


    print("\n========== ACTION FREQUENCY SUMMARY ==========")

    total_actions = sum(action_frequency.values())

    for action_name, count in action_frequency.most_common():

        percentage = (
            (count / total_actions) * 100
            if total_actions > 0
            else 0
       )

        print(
            f"{action_name}: "
            f"{count} times "
            f"({percentage:.2f}%)"
        )

    # ============================================
    # ACTION FREQUENCY GRAPH
    # ============================================

    actions = []
    percentages = []

    for action_name, count in action_frequency.most_common():
        actions.append(action_name)
        percentages.append(
            (count / total_actions) * 100
            if total_actions > 0
            else 0
        )

    plt.figure(figsize=(12, 6))
    plt.bar(actions, percentages)
    plt.title("Action Frequency Distribution")
    plt.xlabel("Action")
    plt.ylabel("Percentage (%)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("outputs/integration_test/action_frequency.png", dpi=300)
    #plt.show()    



    # VISUALIZATION
    

    print("\nGenerating visualization...")

    results = visualization.render_summary(
    history,
    environment,
)
    
    # GENERATE TEST GRAPHS
    figure_paths = visualization.render_test_figures(
        history
    )

    print("\nGenerated test graphs:")
    for figure_name, figure_path in figure_paths.items():
        print(f"  {figure_name}: {figure_path}")


    
    # PRINT RESULTS
    

    print("\n========== RESULTS ==========")

    print(
        "\nInitial map:",
        results["initial_map"],
    )

    print(
        "Final map:",
        results["final_map"],
    )

    print(
        "\nClustering:"
    )

    print(
        "  Before:",
        results[
            "initial_clustering_index"
        ],
    )

    print(
        "  After:",
        results[
            "final_clustering_index"
        ],
    )

    print(
        "\nLand-use distribution BEFORE:"
    )

    print(
        results[
            "initial_land_use_distribution"
        ]
    )

    print(
        "\nLand-use distribution AFTER:"
    )

    print(
        results[
            "final_land_use_distribution"
        ]
    )

    print(
        "\nAgent diversity/convergence BEFORE:"
    )

    print(
        results[
            "initial_diversity_convergence"
        ]
    )

    print(
        "\nAgent diversity/convergence AFTER:"
    )

    print(
        results[
            "final_diversity_convergence"
        ]
    )


    
    # BASIC CHECKS
    

    assert len(city.districts) == DISTRICT_MODE
    assert len(agents) == DISTRICT_MODE
    assert len(history) == ROUNDS + 1

    assert os.path.exists(
        results["initial_map"]
    )
    assert os.path.exists(
    figure_paths["land_use_figure"]
    )

    assert os.path.exists(
        figure_paths["behavior_figure"]
    )

    assert os.path.exists(
        figure_paths["clustering_figure"]
    )

    


if __name__ == "__main__":
    main()