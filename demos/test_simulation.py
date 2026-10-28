#for test only
#from test_agent_action_scoring import test_agent_action_scores
########

from copy import deepcopy
import random
import numpy as np
import os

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


MAP_PATH = "data/taif_map.osm"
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
        num_districts=5,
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


    ####
    # FIXED AGENT INPUT (green prioratized - example scenario 2)
    #influence_rates = [
     #   0.55,  # Economic Growth
     #   0.60,  # Residential Wellbeing
     #   0.65,  # Mobility Oriented
     #   0.85,  # Green  <-- highest influence
      #  0.60,  # Industrial Productivity
  # ]

   # resistance_rates = [
    #    0.50,  # Economic Growth
     #   0.50,  # Residential Wellbeing
     #   0.45,  # Mobility Oriented
      #  0.25,  # Green  <-- lower resistance
     #   0.50,  # Industrial Productivity
  # ]

    ####

    config.agents = [
        AgentSetup(
            agent_id=i,
            agent_type=AGENT_TYPES[i],
            district_id=i,
            neighbor_ids=neighbors[i],
            influence_rate=influence_rates[i],
            resistance_rate=resistance_rates[i],
            user_criteria_weights=USER_WEIGHTS.copy(),
        )
        for i in range(5)
    ]


    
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


    # =========================================================
    # DIAGNOSTIC TEST — ECONOMIC AGENT
    # =========================================================

    #test_agent_action_scores(
     #  agent_behavior=agent_behavior,
      # agent=agents[0],
       #district=city.districts[agents[0].district_id],
       #city=city,
       #config=config,
       #environment=environment,
       #use_saturation=False,
    #)

    # =========================================================
    # DIAGNOSTIC TEST — INDUSTRIAL AGENT
    # =========================================================

    #test_agent_action_scores(
     #  agent_behavior=agent_behavior,
      # agent=agents[4],
       #district=city.districts[agents[4].district_id],
       #city=city,
       #config=config,
       #environment=environment,
       #use_saturation=False,
    #)
    #raise SystemExit


     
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


            environment.apply_action(
                city,
                action.action_name,
                action.target_cells,
            ) 

            print(
                f"Agent {agent.agent_id} applied: "
                f"{action.action_name} "
                f"at {action.target_cells}"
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
    

    assert len(city.districts) == 5
    assert len(agents) == 5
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