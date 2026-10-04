"""
Agents module demonstration.

This demo initializes district agents and displays:
- agent information
- urban criteria
- local performance
- feasible actions
- execution time
"""

import time

from city_evolution_simulator.interfaces import (
    AgentSetup,
    Cell,
    CityState,
    District,
    ScenarioConfig,
    AGENT_PERSONAS,
)

from city_evolution_simulator.agents import DistrictAgentBehavior


def make_config():
    """Create a simple configuration with five district agents."""

    return ScenarioConfig(
        map_source="demo_map",
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=5,
        alpha=0.5,
        random_seed=1,
        agents=[
            AgentSetup(
                agent_id=i,
                agent_type=persona,
                district_id=i,
                neighbor_ids=[],
                influence_rate=0.5,
                resistance_rate=0.5,
                user_criteria_weights={
                    "E": 0.2,
                    "P": 0.2,
                    "A": 0.2,
                    "L": 0.2,
                    "S": 0.2,
                },
            )
            for i, persona in enumerate(AGENT_PERSONAS)
        ],
    )


def make_city():
    """Create a deterministic 15x15 city divided into five districts."""

    cells = []

    for row in range(15):
        row_cells = []

        district_id = row // 3

        for col in range(15):
            row_cells.append(
                Cell(
                    row=row,
                    col=col,
                    district_id=district_id,
                    land_use="residential",
                    features={
                        "num_shops": 1.0,
                        "num_buildings": 2.0,
                        "num_schools": 1.0,
                        "num_mosques": 1.0,
                        "num_clinics": 1.0,
                        "num_parks": 1.0,
                        "num_roads": 1.0,
                        "num_intersections": 1.0,
                        "dist_to_main_road": 1.0,
                        "dist_to_center": 1.0,
                    },
                )
            )

        cells.append(row_cells)

    districts = []

    for district_id in range(5):
        coords = []

        for row in range(district_id * 3, district_id * 3 + 3):
            for col in range(15):
                coords.append((row, col))

        districts.append(
            District(
                district_id=district_id,
                cell_coords=coords,
            )
        )

    return CityState(
        rows=15,
        cols=15,
        cells=cells,
        districts=districts,
    )


def main():
    """Run the Agents module demo."""

    print("\n========================================")
    print("       AGENTS MODULE DEMO")
    print("========================================")

    behavior = DistrictAgentBehavior()
    config = make_config()
    city = make_city()

    start_time = time.perf_counter()

    agents = behavior.initialize_agents(
        config,
        city,
    )

    print(f"\nNumber of agents: {len(agents)}")

    for agent in agents:

        district = city.districts[agent.district_id]

        criteria = behavior.compute_urban_criteria(
            district,
            city,
        )

        performance = behavior.compute_local_performance(
            agent,
            criteria,
            config,
        )

        actions = behavior.get_feasible_actions(
            district,
            city,
        )

        print("\n----------------------------------------")
        print(f"Agent ID          : {agent.agent_id}")
        print(f"Agent Type        : {agent.agent_type}")
        print(f"District          : {agent.district_id}")

        print("\nUrban Criteria:")
        for criterion, value in criteria.items():
            print(f"  {criterion} = {value:.4f}")

        print(f"\nLocal Performance : {performance:.4f}")
        print(f"Feasible Actions  : {len(actions)}")

        print("\nAvailable Actions:")

        action_names = sorted(
            set(action.action_name for action in actions)
        )

        for action_name in action_names:
            print(f"  - {action_name}")

    elapsed = time.perf_counter() - start_time

    print("\n========================================")
    print("             DEMO SUMMARY")
    print("========================================")
    print(f"Agents initialized : {len(agents)}")
    print(f"Districts          : {len(city.districts)}")
    print(f"Execution time     : {elapsed:.6f} seconds")
    print("Status             : SUCCESS")
    print("========================================\n")


if __name__ == "__main__":
    main()
