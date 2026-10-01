"""
Small demo for the Agents module.

This demo initializes district agents, computes urban criteria,
calculates local performance, lists feasible actions, and measures
basic execution time.
"""

import sys
import time
from pathlib import Path


# Allow the demo to import the project package from the src directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))


from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
)
from city_evolution_simulator.interfaces import (
    AgentSetup,
    Cell,
    CityState,
    District,
    ScenarioConfig,
    AGENT_PERSONAS,
    URBAN_CRITERIA,
)


def make_config():
    """Create a small configuration for the Agents demo."""

    agents = []

    for agent_id, agent_type in enumerate(AGENT_PERSONAS):
        agents.append(
            AgentSetup(
                agent_id=agent_id,
                agent_type=agent_type,
                district_id=agent_id,
                neighbor_ids=[
                    i for i in range(5)
                    if i != agent_id
                ],
                influence_rate=0.5,
                resistance_rate=0.5,
                user_criteria_weights={
                    criterion: 0.2
                    for criterion in URBAN_CRITERIA
                },
            )
        )

    return ScenarioConfig(
        map_source="demo",
        agents=agents,
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=30,
        alpha=0.5,
        random_seed=42,
    )


def make_city():
    """Create a small city state for the Agents demo."""

    rows = 15
    cols = 15

    cells = []

    for row in range(rows):
        row_cells = []

        for col in range(cols):
            district_id = min(row // 3, 4)

            cell = Cell(
                row=row,
                col=col,
                district_id=district_id,
                land_use="residential",
                features={
                    "shops": 1,
                    "buildings": 1,
                    "schools": 1,
                    "hospitals": 1,
                    "mosques": 1,
                    "parks": 1,
                    "roads": 1,
                    "intersections": 1,
                    "distance_to_main_road": 1,
                    "distance_to_city_center": 5,
                    "industrial": 1,
                },
            )

            row_cells.append(cell)

        cells.append(row_cells)

    districts = []

    for district_id in range(5):
        cell_coords = []

        start_row = district_id * 3
        end_row = start_row + 3

        for row in range(start_row, end_row):
            for col in range(cols):
                cell_coords.append((row, col))

        districts.append(
            District(
                district_id=district_id,
                cell_coords=cell_coords,
            )
        )

    return CityState(
        rows=rows,
        cols=cols,
        cells=cells,
        districts=districts,
    )


def main():
    """Run the Agents module demo."""

    behavior = DistrictAgentBehavior()
    config = make_config()
    city = make_city()

    start_time = time.perf_counter()

    agents = behavior.initialize_agents(
        config,
        city,
    )

    print("\n========== AGENTS DEMO ==========")
    print(f"Number of agents : {len(agents)}")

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

        print("\n---------------------------------")
        print(f"Agent ID          : {agent.agent_id}")
        print(f"Agent type        : {agent.agent_type}")
        print(f"District          : {agent.district_id}")
        print(f"Urban Criteria    : {criteria}")
        print(f"Local Performance : {performance:.4f}")
        print(f"Feasible actions  : {len(actions)}")

    elapsed = time.perf_counter() - start_time

    print("\n---------------------------------")
    print(f"Execution time    : {elapsed:.6f} seconds")
    print("=================================\n")


if __name__ == "__main__":
    main()