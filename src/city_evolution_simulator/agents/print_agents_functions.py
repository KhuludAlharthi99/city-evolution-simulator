"""
Full diagnostic review for the Agent Behavior module.

Purpose
-------
This file does NOT change the simulator.
It only calls the functions in agent_behavior.py and prints their outputs


"""

from copy import deepcopy

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    AgentSetup,
)

from city_evolution_simulator.environment import CityEnvironment

from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
    PERSONALITY_WEIGHTS,
    ACTION_BANK,
    ACTION_TARGET_FEATURE,
    REMOVAL_ACTIONS,
)

# ACTION_TARGET_LAND_USE exists in the new clustering version.
# This makes the test still run if an older version is temporarily used.
try:
    from city_evolution_simulator.agents.agent_behavior import (
        ACTION_TARGET_LAND_USE,
    )
except ImportError:
    ACTION_TARGET_LAND_USE = {}


# =========================================================
# TEST CONFIGURATION
# =========================================================

MAP_PATH = "data/taif_map.osm"

GRID_ROWS = 15
GRID_COLS = 15
NUM_DISTRICTS = 5
RANDOM_SEED = 42

# Use personality only so the Agent Behavior module can be
# reviewed without user preference changing the result.
ALPHA = 1.0

AGENT_TYPES = [
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
]

INFLUENCE_RATES = [
    0.80,
    0.60,
    0.70,
    0.50,
    0.65,
]

RESISTANCE_RATES = [
    0.30,
    0.50,
    0.40,
    0.60,
    0.45,
]

# These do not affect Local Performance while ALPHA = 1.0,
# but AgentSetup still receives valid weights.
USER_WEIGHTS = {
    "E": 0.20,
    "P": 0.20,
    "A": 0.20,
    "L": 0.20,
    "S": 0.20,
}


# =========================================================
# SMALL HELPERS FOR THE TEST FILE
# =========================================================

def section(title):
    print("\n")
    print("=" * 120)
    print(title)
    print("=" * 120)


def subsection(title):
    print("\n" + "-" * 120)
    print(title)
    print("-" * 120)


def get_district(city, district_id):
    return next(
        district
        for district in city.districts
        if district.district_id == district_id
    )


def find_neighbors(city):
    """
    Rebuild district-neighbor IDs for AgentSetup.
    This belongs to the test setup, not Agent Behavior.
    """

    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    for row in range(city.rows):
        for col in range(city.cols):

            current_id = city.cells[row][col].district_id

            # Only right/down are needed here because the relationship
            # is added in both directions.
            for next_row, next_col in (
                (row + 1, col),
                (row, col + 1),
            ):

                if (
                    next_row >= city.rows
                    or next_col >= city.cols
                ):
                    continue

                other_id = city.cells[next_row][next_col].district_id

                if current_id != other_id:
                    neighbors[current_id].add(other_id)
                    neighbors[other_id].add(current_id)

    return {
        district_id: sorted(ids)
        for district_id, ids in neighbors.items()
    }


def calculate_final_weights(agent, config):
    """
    Reproduce only the final-weight calculation for display purposes.
    The actual performance value is still obtained from the real
    compute_local_performance() function.
    """

    return {
        criterion: (
            config.alpha * agent.personality_weights[criterion]
            + (1.0 - config.alpha)
            * agent.user_criteria_weights[criterion]
        )
        for criterion in ["E", "P", "A", "L", "S"]
    }


def print_criteria(criteria):
    print(
        f"E={criteria['E']:.6f}  "
        f"P={criteria['P']:.6f}  "
        f"A={criteria['A']:.6f}  "
        f"L={criteria['L']:.6f}  "
        f"S={criteria['S']:.6f}"
    )


# =========================================================
# MAIN REVIEW
# =========================================================

def main():

    environment = CityEnvironment()
    behavior = DistrictAgentBehavior()

    # -----------------------------------------------------
    # BUILD INITIAL CITY
    # -----------------------------------------------------

    section("SETUP: GENERATE INITIAL CITY")

    config = ScenarioConfig(
        map_source=MAP_PATH,
        grid_rows=GRID_ROWS,
        grid_cols=GRID_COLS,
        num_districts=NUM_DISTRICTS,
        max_iterations=1,
        alpha=ALPHA,
        random_seed=RANDOM_SEED,
        agents=[],
    )

    city = environment.generate(config)

    print(f"Map: {MAP_PATH}")
    print(f"Grid: {city.rows} x {city.cols}")
    print(f"Districts: {len(city.districts)}")
    print(f"Alpha: {config.alpha}")

    district_neighbors = find_neighbors(city)

    config.agents = [
        AgentSetup(
            agent_id=i,
            agent_type=AGENT_TYPES[i],
            district_id=i,
            neighbor_ids=district_neighbors[i],
            influence_rate=INFLUENCE_RATES[i],
            resistance_rate=RESISTANCE_RATES[i],
            user_criteria_weights=USER_WEIGHTS.copy(),
        )
        for i in range(5)
    ]


    # =====================================================
    # FUNCTION 1: initialize_agents()
    # =====================================================

    section("FUNCTION 1: initialize_agents()")

    agents = behavior.initialize_agents(
        config,
        city,
    )

    print(
        "Expected: 5 agents, correct personality type/district, "
        "personality copied into initial belief weights."
    )

    for agent in agents:
        print(f"\nAgent {agent.agent_id}")
        print(f"  type:              {agent.agent_type}")
        print(f"  district:          {agent.district_id}")
        print(f"  neighbors:         {agent.neighbor_ids}")
        print(f"  influence_rate:    {agent.influence_rate}")
        print(f"  resistance_rate:   {agent.resistance_rate}")
        print(f"  personality:       {agent.personality_weights}")
        print(f"  belief:            {agent.belief_weights}")
        print(f"  user weights:      {agent.user_criteria_weights}")

        expected = PERSONALITY_WEIGHTS[agent.agent_type]

        print(
            "  personality correct:",
            agent.personality_weights == expected,
        )

        print(
            "  belief starts equal to personality:",
            agent.belief_weights == agent.personality_weights,
        )


    # =====================================================
    # FUNCTION 2: compute_urban_criteria()
    # =====================================================

    section("FUNCTION 2: compute_urban_criteria()")

    print(
        "Expected: each district gets E, P, A, L and S based on "
        "the raw features of that district."
    )

    criteria_by_agent = {}

    for agent in agents:

        district = get_district(
            city,
            agent.district_id,
        )

        criteria = behavior.compute_urban_criteria(
            district,
            city,
        )

        criteria_by_agent[agent.agent_id] = criteria

        print(
            f"\nAgent {agent.agent_id} "
            f"({agent.agent_type}) - District {agent.district_id}"
        )

        print_criteria(criteria)

        print(
            "  district.criteria updated:",
            district.criteria == criteria,
        )


    # =====================================================
    # FUNCTION 3: compute_local_performance()
    # =====================================================

    section("FUNCTION 3: compute_local_performance()")

    print(
        "Expected: Performance = wE*E - wP*P + wA*A + wL*L + wS*S"
    )

    performance_by_agent = {}

    for agent in agents:

        criteria = criteria_by_agent[agent.agent_id]

        performance = behavior.compute_local_performance(
            agent,
            criteria,
            config,
        )

        performance_by_agent[agent.agent_id] = performance

        final_weights = calculate_final_weights(
            agent,
            config,
        )

        e_part = final_weights["E"] * criteria["E"]
        p_part = -final_weights["P"] * criteria["P"]
        a_part = final_weights["A"] * criteria["A"]
        l_part = final_weights["L"] * criteria["L"]
        s_part = final_weights["S"] * criteria["S"]

        manual = (
            e_part
            + p_part
            + a_part
            + l_part
            + s_part
        )

        print(
            f"\nAgent {agent.agent_id} "
            f"({agent.agent_type})"
        )

        print(f"  final weights: {final_weights}")

        print(
            f"  E contribution: {e_part:+.8f}"
        )
        print(
            f"  P contribution: {p_part:+.8f}"
        )
        print(
            f"  A contribution: {a_part:+.8f}"
        )
        print(
            f"  L contribution: {l_part:+.8f}"
        )
        print(
            f"  S contribution: {s_part:+.8f}"
        )

        print(
            f"  module performance: {performance:+.8f}"
        )

        print(
            f"  manual performance: {manual:+.8f}"
        )

        print(
            "  formula match:",
            abs(performance - manual) < 1e-9,
        )


    # =====================================================
    # FUNCTION 4: _count_same_land_use_neighbors()
    # =====================================================

    section(
        "FUNCTION 4: _count_same_land_use_neighbors()"
    )

    if not ACTION_TARGET_LAND_USE:

        print(
            "ACTION_TARGET_LAND_USE was not found in agent_behavior.py."
        )
        print(
            "This means the currently imported module is probably "
            "the older target-selection version."
        )

    else:

        print(
            "Expected: for a selected land-use target, count only "
            "UP/DOWN/LEFT/RIGHT neighbors already classified as "
            "the desired land-use."
        )

        for agent in agents:

            district = get_district(
                city,
                agent.district_id,
            )

            print(
                f"\nAgent {agent.agent_id} "
                f"({agent.agent_type})"
            )

            for action_name, target_land_use in (
                ACTION_TARGET_LAND_USE.items()
            ):

                target_cell = behavior._select_target_cell(
                    action_name,
                    district,
                    city,
                )

                if target_cell is None:
                    print(
                        f"  {action_name:<28} -> no target"
                    )
                    continue

                count = (
                    behavior._count_same_land_use_neighbors(
                        target_cell,
                        city,
                        target_land_use,
                    )
                )

                print(
                    f"  {action_name:<28} "
                    f"target=({target_cell.row}, {target_cell.col}) "
                    f"current_land_use={target_cell.land_use:<12} "
                    f"wanted={target_land_use:<11} "
                    f"same-type neighbors={count}"
                )


    # =====================================================
    # FUNCTION 5: _select_target_cell()
    # =====================================================

    section("FUNCTION 5: _select_target_cell()")

    print(
        "Expected:"
    )
    print(
        "  - land-use additions expand next to an existing "
        "same-type classified cell when possible"
    )
    print(
        "  - removal actions target cells that actually contain "
        "the feature"
    )
    print(
        "  - non-land-use additions keep the normal feature-based "
        "fallback rule"
    )

    for agent in agents:

        district = get_district(
            city,
            agent.district_id,
        )

        print(
            f"\nAgent {agent.agent_id} "
            f"({agent.agent_type}) - District {agent.district_id}"
        )

        for action_name in ACTION_BANK:

            target_cell = behavior._select_target_cell(
                action_name,
                district,
                city,
            )

            if target_cell is None:
                print(
                    f"  {action_name:<29} -> NO FEASIBLE TARGET"
                )
                continue

            feature_name = ACTION_TARGET_FEATURE.get(
                action_name
            )

            feature_amount = None

            if feature_name is not None:
                feature_amount = target_cell.features.get(
                    feature_name,
                    0.0,
                )

            extra = ""

            if action_name in ACTION_TARGET_LAND_USE:

                wanted = ACTION_TARGET_LAND_USE[action_name]

                neighbor_count = (
                    behavior._count_same_land_use_neighbors(
                        target_cell,
                        city,
                        wanted,
                    )
                )

                extra = (
                    f", wanted_land_use={wanted}, "
                    f"same-type neighbors={neighbor_count}"
                )

            elif action_name in REMOVAL_ACTIONS:
                extra = ", removal action"

            print(
                f"  {action_name:<29} "
                f"-> ({target_cell.row}, {target_cell.col}), "
                f"land_use={target_cell.land_use}, "
                f"{feature_name}={feature_amount}"
                f"{extra}"
            )


    # =====================================================
    # FUNCTION 6: select_action()
    # =====================================================

    section("FUNCTION 6: select_action()")

    print(
        "Expected: test all actions on copied cities and choose "
        "the action with the highest positive Local Performance "
        "improvement."
    )

    for agent in agents:

        district = get_district(
            city,
            agent.district_id,
        )

        current_criteria = behavior.compute_urban_criteria(
            district,
            city,
        )

        current_performance = (
            behavior.compute_local_performance(
                agent,
                current_criteria,
                config,
            )
        )

        choice = behavior.select_action(
            agent,
            district,
            city,
            current_performance,
            config,
            environment,
        )

        print(
            f"\nAgent {agent.agent_id} "
            f"({agent.agent_type})"
        )

        print("  current criteria:")
        print(
            "   ",
            end="",
        )
        print_criteria(current_criteria)

        print(
            f"  current performance: "
            f"{current_performance:+.8f}"
        )

        if choice is None:
            print(
                "  chosen action: NONE "
                "(no action had a positive improvement)"
            )
            continue

        print(
            f"  chosen action: {choice.action_name}"
        )

        print(
            f"  target: {choice.target_cells}"
        )

        # -------------------------------------------------
        # Verify what the chosen action actually changes.
        # This is not a new Agent Behavior function.
        # It is only a useful check around select_action().
        # -------------------------------------------------

        test_city = deepcopy(city)

        environment.apply_action(
            test_city,
            choice.action_name,
            choice.target_cells,
        )

        test_district = get_district(
            test_city,
            agent.district_id,
        )

        new_criteria = behavior.compute_urban_criteria(
            test_district,
            test_city,
        )

        new_performance = (
            behavior.compute_local_performance(
                agent,
                new_criteria,
                config,
            )
        )

        print("  criteria after chosen action:")
        print(
            "   ",
            end="",
        )
        print_criteria(new_criteria)

        print("  criterion changes:")

        for criterion in [
            "E",
            "P",
            "A",
            "L",
            "S",
        ]:
            delta = (
                new_criteria[criterion]
                - current_criteria[criterion]
            )

            print(
                f"    Δ{criterion} = {delta:+.8f}"
            )

        print(
            f"  performance after action: "
            f"{new_performance:+.8f}"
        )

        print(
            f"  ΔLocal Performance: "
            f"{new_performance - current_performance:+.8f}"
        )


    # =====================================================
    # FINAL QUICK SUMMARY
    # =====================================================

    section("FINAL QUICK SUMMARY")

    print(
        "If everything is behaving correctly, check that:"
    )

    print(
        "1. initialize_agents() gives each agent the correct "
        "personality, district, rates and neighbors."
    )

    print(
        "2. compute_urban_criteria() returns E/P/A/L/S for every "
        "district and updates district.criteria."
    )

    print(
        "3. compute_local_performance() exactly matches the manually "
        "printed weighted formula."
    )

    print(
        "4. _count_same_land_use_neighbors() counts only direct "
        "same-type neighbors."
    )

    print(
        "5. _select_target_cell() places commercial/residential/"
        "industrial/green additions beside existing clusters when "
        "such candidates exist."
    )

    print(
        "6. select_action() returns a positive-improvement action "
        "that makes sense for the agent personality."
    )


 


if __name__ == "__main__":
    main()