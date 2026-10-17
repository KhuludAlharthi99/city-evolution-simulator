"""
Test whether each agent's INITIAL chosen action fits its personality.

Place in:
    demos/test_initial_personality_actions.py

Run:
    $env:PYTHONPATH="$PWD\\src"
    py demos\\test_initial_personality_actions.py
"""

from copy import deepcopy

from city_evolution_simulator.interfaces import ScenarioConfig, AgentSetup
from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
    ACTION_BANK,
)

MAP_PATH = "data/taif_map.osm"
ALPHA = 1.0

AGENT_TYPES = [
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
]

INFLUENCE_RATES = [0.80, 0.60, 0.70, 0.50, 0.65]
RESISTANCE_RATES = [0.30, 0.50, 0.40, 0.60, 0.45]

USER_WEIGHTS = {
    "E": 0.20,
    "P": 0.20,
    "A": 0.20,
    "L": 0.20,
    "S": 0.20,
}

EXPECTED_ACTIONS = {
    "economic_growth": {
        "Build Commercial Center",
        "Add Shop",
    },
    "residential_wellbeing": {
        "Add Residential Building",
        "Develop Urban Park",
        "Create Green Corridor",
        "Add School",
        "Add Hospital",
    },
    "mobility_oriented": {
        "Add Public Transport Hub",
        "Expand Road Access",
    },
    "green": {
        "Develop Urban Park",
        "Create Green Corridor",
        "Remove Road Access",
        "Remove Industrial Unit",
    },
    "industrial_productivity": {
        "Build Industrial Zone",
    },
}


def find_neighbors(city):
    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    for row in range(city.rows):
        for col in range(city.cols):
            current_id = city.cells[row][col].district_id

            for nr, nc in ((row + 1, col), (row, col + 1)):
                if nr >= city.rows or nc >= city.cols:
                    continue

                other_id = city.cells[nr][nc].district_id

                if current_id != other_id:
                    neighbors[current_id].add(other_id)
                    neighbors[other_id].add(current_id)

    return {
        district_id: sorted(ids)
        for district_id, ids in neighbors.items()
    }


def get_district(city, district_id):
    return next(
        d for d in city.districts
        if d.district_id == district_id
    )


def score_action(
    behavior,
    environment,
    agent,
    district,
    city,
    config,
    current_criteria,
    current_performance,
    action_name,
):
    target_cell = behavior._select_target_cell(
        action_name,
        district,
        city,
    )

    if target_cell is None:
        return None

    target_coord = (target_cell.row, target_cell.col)

    temp_city = deepcopy(city)

    environment.apply_action(
        temp_city,
        action_name,
        [target_coord],
    )

    temp_district = get_district(
        temp_city,
        district.district_id,
    )

    new_criteria = behavior.compute_urban_criteria(
        temp_district,
        temp_city,
    )

    new_performance = behavior.compute_local_performance(
        agent,
        new_criteria,
        config,
    )

    deltas = {
        key: new_criteria[key] - current_criteria[key]
        for key in ["E", "P", "A", "L", "S"]
    }

    return {
        "action": action_name,
        "target": target_coord,
        "deltas": deltas,
        "delta_lp": new_performance - current_performance,
    }


def main():
    environment = CityEnvironment()
    behavior = DistrictAgentBehavior()

    config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=1,
        alpha=ALPHA,
        random_seed=42,
        agents=[],
    )

    print("\nGenerating initial city...")
    city = environment.generate(config)

    neighbors = find_neighbors(city)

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

    agents = behavior.initialize_agents(config, city)

    print("\nAlpha = 1.0 -> personality only, before Cultural Evolution")

    for agent in agents:
        district = get_district(city, agent.district_id)

        current_criteria = behavior.compute_urban_criteria(
            district,
            city,
        )

        current_performance = behavior.compute_local_performance(
            agent,
            current_criteria,
            config,
        )

        print("\n" + "=" * 120)
        print(f"AGENT {agent.agent_id}: {agent.agent_type}")
        print("Personality:", agent.personality_weights)

        print(
            f"Current criteria: "
            f"E={current_criteria['E']:.6f} "
            f"P={current_criteria['P']:.6f} "
            f"A={current_criteria['A']:.6f} "
            f"L={current_criteria['L']:.6f} "
            f"S={current_criteria['S']:.6f}"
        )

        print(
            f"Current Local Performance: "
            f"{current_performance:+.8f}"
        )

        results = []

        for action_name in ACTION_BANK:
            result = score_action(
                behavior,
                environment,
                agent,
                district,
                city,
                config,
                current_criteria,
                current_performance,
                action_name,
            )

            if result is not None:
                results.append(result)

        results.sort(
            key=lambda x: x["delta_lp"],
            reverse=True,
        )

        print("\nACTION RANKING")
        print("-" * 120)

        for rank, result in enumerate(results, start=1):
            d = result["deltas"]

            print(
                f"{rank:>2}. "
                f"{result['action']:<29} "
                f"target={str(result['target']):<10} "
                f"ΔE={d['E']:+.6f} "
                f"ΔP={d['P']:+.6f} "
                f"ΔA={d['A']:+.6f} "
                f"ΔL={d['L']:+.6f} "
                f"ΔS={d['S']:+.6f} "
                f"ΔLP={result['delta_lp']:+.8f}"
            )

        chosen = behavior.select_action(
            agent,
            district,
            city,
            current_performance,
            config,
            environment,
        )

        print("\nSELECT_ACTION() RESULT")

        if chosen is None:
            print("Chosen action: NONE")
            print("VERDICT: CHECK")
            continue

        print(f"Chosen action: {chosen.action_name}")
        print(f"Target: {chosen.target_cells}")

        if chosen.action_name in EXPECTED_ACTIONS[agent.agent_type]:
            print("VERDICT: PASS - suitable for this personality")
        else:
            print("VERDICT: CHECK - not in expected personality-action set")

        top_delta = results[0]["delta_lp"]
        chosen_delta = next(
            r["delta_lp"]
            for r in results
            if r["action"] == chosen.action_name
        )

        print(
            "select_action matches best ΔLP/tie:",
            abs(chosen_delta - top_delta) <= 1e-9,
        )


if __name__ == "__main__":
    main()
