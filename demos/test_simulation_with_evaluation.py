from copy import deepcopy
import os
import random
import numpy as np
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from datetime import datetime

from Evaluation.computational_performance import (
    BASELINE_RUNS,
    CSV_PATH,
    REFERENCE_PATH,
    start_measurement,
    stop_measurement,
    load_reference,
    save_reference,
    calculate_computational_cost,
    build_evaluation_rows,
    save_evaluation_rows,
    )

from Evaluation.memory_usage_tracker import MemoryUsageTracker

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

DISTRICT_MODE = 5   # change to 5 or 15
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


def run_simulation(simulation_id):

    #start measuring time and memory usage for the simulation
    start_time = start_measurement()
    
    # Create the detailed memory tracker, tracks memory usage at each stage and each round.
    tracker = MemoryUsageTracker(
        simulation_id=simulation_id,
        rounds=ROUNDS,
    )
    
    #CREATE MODULES
    environment = CityEnvironment()
    agent_behavior = DistrictAgentBehavior()
    culture = BeliefSpaceCulturalEvolution()
    visualization = CityVisualization(
        output_dir= "outputs/integration_test"
    )
    
    #track memory after creating modules
    tracker.record("CREATE MODULES")

    
    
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
    
    #track memory after the scenario configration
    tracker.record("SCENARIO CONFIG")

    print("\nGenerating city...")

    city = environment.generate(config)
    
    #track memory after generating the city environment
    tracker.record("GENERATING CITY")

    print(
        f"City generated: "
        f"{city.rows} x {city.cols}"
    )


    #FIND REAL DISTRICT NEIGHBORS

    neighbors = find_neighbors(city)
    
    #track memory after finding the district neighbors
    tracker.record("FIND NEIGHBORS")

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
    
    
        #######################
    # FIXED AGENT INPUT (green prioratized - example scenario 2)
    #influence_rates = [
         #0.55,  # Economic Growth
         #0.60,  # Residential Wellbeing
         #0.65,  # Mobility Oriented
         #0.85,  # Green  <-- highest influence
         #0.60,  # Industrial Productivity
    #]
    
    #resistance_rates = [
        #0.50,  # Economic Growth
        #0.50,  # Residential Wellbeing
        #0.45,  # Mobility Oriented
        #0.25,  # Green  <-- lower resistance
        #0.50,  # Industrial Productivity
    #]
    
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


    
    #INITIALIZE AGENTS
    agents = agent_behavior.initialize_agents(
        config,
        city,
    )
    
    #track memory after initializing the agents
    tracker.record("INITIALIZE AGENTS")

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
    
    #track memory after saving the initial state
    tracker.record("SAVE INITIAL STATE")


    


     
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
        
        #track memory for each round
        tracker.record(f"ROUND {step}")


    # VISUALIZATION
    print("\nGenerating visualization...")

    results = visualization.render_summary(
    history,
    environment,
)
  
  
    # CALCULATE METRICS FOR EVERY ROUND
    round_metrics = []

    for state in history:

        # Calculate diversity and convergence for this round.
        behavior_metrics = visualization.compute_diversity_convergence(
            state.agents
        )

        # Calculate spatial clustering for this round.
        clustering = visualization.compute_clustering_index(
        state.city
        )

        # Calculate land-use distribution for this round.
        land_use_distribution = visualization.compute_land_use_distribution(
            state.city
        )

        # Store all metrics for this round.
        round_metrics.append({
            "round": state.step,
            "diversity": behavior_metrics["diversity"],
            "convergence": behavior_metrics["convergence"],
            "clustering": clustering,
            "land_use_distribution": land_use_distribution,
        })


    
    #track memory after generating the visualization
    tracker.record("VISUALIZATION")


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
    
    #track memory after results checking and printing
    tracker.record("PRINT RESULTS")
    
    #end of measuring overall time and memory usage for the simulation
    measurement = stop_measurement(start_time)

    tracker.save(   
        final_peak_memory_bytes=measurement["peak_memory_bytes"]
    )


    rows = build_evaluation_rows(
        simulation_id=simulation_id,
        rounds=ROUNDS,
        round_metrics=round_metrics,
        measurement=measurement,
    )

    return rows, measurement


    
#this main function controls the flow of the simulation and evaluation process,
#by running the simulation, build a new baseline reference or use an existing one
#to calculate the computational cost of the simulation
#and save the evaluation results to a CSV file.
def main():

    reference = load_reference()

    #run multiple baseline simulations to establish a reference for computational cost
    if reference is None:

        rows = []
        measurements = []


        for run_number in range(1, BASELINE_RUNS + 1):

            simulation_id = f"baseline_{run_number:02d}"

            simulation_rows, measurement = run_simulation(
                simulation_id
            )

            rows.extend(simulation_rows)

            measurements.append(measurement)

        # Calculate and save the frozen baseline references.
        reference = save_reference(measurements)

    else:

        simulation_id = simulation_id = datetime.now().strftime("simulation_%Y%m%d_%H%M%S")

        simulation_rows, _ = run_simulation(
            simulation_id
        )

        rows = simulation_rows


    for row in rows:

        # Skip rows that do not represent the final round.
        if row["round"] != row["rounds"]:
            continue


        # Calculate the overall computational cost.
        row["computational_cost"] = calculate_computational_cost(
            execution_time_seconds=float(
                row["execution_time_seconds"]
            ),

            peak_memory_mib=float(
                row["peak_memory_mib"]
            ),

            reference=reference,
        )
        
    save_evaluation_rows(rows)

if __name__ == "__main__":
    main()