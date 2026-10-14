"""
Economic-priority 30-round experiment.

User controls:
- preferred urban criteria
- alpha
- influence rates
- resistance rates
"""

from copy import deepcopy
from pathlib import Path

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    AgentSetup,
    SimulationState,
)

from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents.agent_behavior import DistrictAgentBehavior
from city_evolution_simulator.cultural_evolution import BeliefSpaceCulturalEvolution
from city_evolution_simulator.visualization import CityVisualization


MAP_PATH = "data/taif_map.osm"
ROUNDS = 30
OUTPUT_DIR = Path("outputs/economic_priority_30_rounds")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# User preference: strongly prioritize Economic Value.
ALPHA = 0.30

USER_WEIGHTS = {
    "E": 1.00,
    "P": 0.00,
    "A": 0.00,
    "L": 0.00,
    "S": 0.00,
}

# User-defined cultural rates.
# Order:
# 0 Economic Growth
# 1 Residential Wellbeing
# 2 Mobility-Oriented
# 3 Green
# 4 Industrial Productivity
INFLUENCE_RATES = [0.80, 0.60, 0.70, 0.50, 0.65]
RESISTANCE_RATES = [0.30, 0.50, 0.40, 0.60, 0.45]

AGENT_TYPES = [
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
]


def find_neighbors(city):
    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    for row in range(city.rows):
        for col in range(city.cols):
            current = city.cells[row][col].district_id

            for next_row, next_col in (
                (row + 1, col),
                (row, col + 1),
            ):
                if next_row >= city.rows or next_col >= city.cols:
                    continue

                other = city.cells[next_row][next_col].district_id

                if current != other:
                    neighbors[current].add(other)
                    neighbors[other].add(current)

    return {
        district_id: sorted(ids)
        for district_id, ids in neighbors.items()
    }


def save_experiment_config():
    text = [
        "ECONOMIC-PRIORITY EXPERIMENT",
        "============================",
        "",
        f"Rounds: {ROUNDS}",
        f"Map: {MAP_PATH}",
        f"Alpha: {ALPHA}",
        f"User criteria weights: {USER_WEIGHTS}",
        f"Influence rates: {INFLUENCE_RATES}",
        f"Resistance rates: {RESISTANCE_RATES}",
        "",
        "Cultural interaction:",
        "Each agent may be influenced by all neighboring agents per round.",
    ]

    (OUTPUT_DIR / "experiment_config.txt").write_text(
        "\n".join(text),
        encoding="utf-8",
    )


def main():
    save_experiment_config()

    environment = CityEnvironment()
    agent_behavior = DistrictAgentBehavior()
    culture = BeliefSpaceCulturalEvolution()
    visualization = CityVisualization(
        output_dir=str(OUTPUT_DIR)
    )

    config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=ROUNDS,
        alpha=ALPHA,
        random_seed=42,
        agents=[],
    )

    print("\nGenerating city...")
    city = environment.generate(config)

    print(f"City generated: {city.rows} x {city.cols}")

    neighbors = find_neighbors(city)

    print("\nDistrict neighbors:")
    for district_id, ids in neighbors.items():
        print(f"  District {district_id}: {ids}")

    config.agents = [
        AgentSetup(
            agent_id=i,
            agent_type=AGENT_TYPES[i],
            district_id=i,
            neighbor_ids=neighbors[i],
            influence_rate=INFLUENCE_RATES[i],
            resistance_rate=RESISTANCE_RATES[i],
            user_criteria_weights=USER_WEIGHTS.copy(),
        )
        for i in range(5)
    ]

    agents = agent_behavior.initialize_agents(
        config,
        city,
    )

    print("\nAgents initialized:")
    for agent in agents:
        print(
            f"  Agent {agent.agent_id}: "
            f"{agent.agent_type} -> District {agent.district_id}"
        )
        print(
            f"      influence={agent.influence_rate}, "
            f"resistance={agent.resistance_rate}"
        )

    print("\nUser preferred criteria:", USER_WEIGHTS)
    print(
        f"Alpha = {ALPHA} "
        f"({ALPHA:.0%} agent personality, "
        f"{1 - ALPHA:.0%} user preference)"
    )

    history = [
        SimulationState(
            city=deepcopy(city),
            agents=deepcopy(agents),
            step=0,
        )
    ]

    for step in range(1, ROUNDS + 1):
        print(f"\n========== ROUND {step} ==========")

        # A. Initial action selection
        for agent in agents:
            district = city.districts[agent.district_id]

            criteria = agent_behavior.compute_urban_criteria(
                district,
                city,
            )

            performance = agent_behavior.compute_local_performance(
                agent,
                criteria,
                config,
            )

            agent.initial_action = agent_behavior.select_action(
                agent,
                district,
                city,
                performance,
                config,
                environment,
            )

            agent.final_action = agent.initial_action

            action_name = (
                agent.initial_action.action_name
                if agent.initial_action
                else "None"
            )

            print(
                f"Agent {agent.agent_id} "
                f"initial action: {action_name}"
            )

        # B. Cultural evolution
        changed_agents = culture.step(agents)

        print(
            "Agents changed by culture:",
            changed_agents,
        )

        # C. Changed agents reconsider
        for agent in agents:
            if agent.agent_id not in changed_agents:
                continue

            district = city.districts[agent.district_id]

            criteria = agent_behavior.compute_urban_criteria(
                district,
                city,
            )

            performance = agent_behavior.compute_local_performance(
                agent,
                criteria,
                config,
            )

            agent.final_action = agent_behavior.select_action(
                agent,
                district,
                city,
                performance,
                config,
                environment,
            )

        # D. Apply final actions
        for agent in agents:
            action = agent.final_action

            if action is None:
                print(f"Agent {agent.agent_id}: no action applied")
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

        # E. Save round
        history.append(
            SimulationState(
                city=deepcopy(city),
                agents=deepcopy(agents),
                step=step,
            )
        )

    print("\nGenerating visualization...")

    results = visualization.render_summary(
        history,
        environment,
    )

    print("\n========== RESULTS ==========")
    print("\nInitial map:", results["initial_map"])
    print("Final map:", results["final_map"])

    print("\nClustering:")
    print("  Before:", results["initial_clustering_index"])
    print("  After:", results["final_clustering_index"])

    print("\nLand-use distribution BEFORE:")
    print(results["initial_land_use_distribution"])

    print("\nLand-use distribution AFTER:")
    print(results["final_land_use_distribution"])

    print("\nAgent diversity/convergence BEFORE:")
    print(results["initial_diversity_convergence"])

    print("\nAgent diversity/convergence AFTER:")
    print(results["final_diversity_convergence"])

    summary_lines = [
        "ECONOMIC-PRIORITY 30-ROUND RESULTS",
        "==================================",
        "",
        f"Alpha: {ALPHA}",
        f"User weights: {USER_WEIGHTS}",
        f"Influence rates: {INFLUENCE_RATES}",
        f"Resistance rates: {RESISTANCE_RATES}",
        "",
        f"Initial map: {results['initial_map']}",
        f"Final map: {results['final_map']}",
        "",
        f"Clustering before: {results['initial_clustering_index']}",
        f"Clustering after: {results['final_clustering_index']}",
        "",
        "Land-use distribution BEFORE:",
        str(results["initial_land_use_distribution"]),
        "",
        "Land-use distribution AFTER:",
        str(results["final_land_use_distribution"]),
        "",
        "Agent diversity/convergence BEFORE:",
        str(results["initial_diversity_convergence"]),
        "",
        "Agent diversity/convergence AFTER:",
        str(results["final_diversity_convergence"]),
    ]

    (OUTPUT_DIR / "results_summary.txt").write_text(
        "\n".join(summary_lines),
        encoding="utf-8",
    )

    print("\nExperiment files saved in:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
