from copy import deepcopy

from city_evolution_simulator.environment import (
    CityEnvironment,
)

from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
    ACTION_BANK,
)

from city_evolution_simulator.scenario.scenario_config import (
    CityScenarioConfig,
)

from city_evolution_simulator.interfaces import (
    AgentSetup,
)


# =========================================================
# TEST SETTINGS
# =========================================================

MAP_PATH = "data/taif_map.osm"


# We need all 5 agents because the scenario validator requires
# exactly one agent for every district.
ALL_AGENTS = [
    {
        "agent_id": 0,
        "agent_type": "green",
        "district_id": 0,
    },
    {
        "agent_id": 1,
        "agent_type": "residential_wellbeing",
        "district_id": 1,
    },
    {
        "agent_id": 2,
        "agent_type": "mobility_oriented",
        "district_id": 2,
    },
    {
        "agent_id": 3,
        "agent_type": "economic_growth",
        "district_id": 3,
    },
    {
        "agent_id": 4,
        "agent_type": "industrial_productivity",
        "district_id": 4,
    },
]


# Only these three agents will be printed and tested.
TEST_TYPES = {
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
    
}


# =========================================================
# BUILD AGENT SETUPS
# =========================================================

agent_setups = []


for agent_info in ALL_AGENTS:

    agent_setups.append(
        AgentSetup(
            agent_id=
                agent_info["agent_id"],

            agent_type=
                agent_info["agent_type"],

            district_id=
                agent_info["district_id"],

            neighbor_ids=[],

            influence_rate=
                0.5,

            resistance_rate=
                0.5,

            # User preferences will not affect this test
            # because alpha is set to 1.0.
            user_criteria_weights={
                "E": 0.20,
                "P": 0.20,
                "A": 0.20,
                "L": 0.20,
                "S": 0.20,
            },
        )
    )


# =========================================================
# BUILD SCENARIO CONFIG
# =========================================================

builder = (
    CityScenarioConfig()
)


config = (
    builder.build_config(

        map_source=
            MAP_PATH,

        agent_setups=
            agent_setups,

        overrides={
            "config_path":
                "config/default_config.yaml",

            # alpha = 1 means:
            # only personality weights affect Local Performance.
            "alpha":
                1.0,
        },
    )
)


builder.validate(
    config
)


# =========================================================
# GENERATE CITY
# =========================================================

environment = (
    CityEnvironment()
)


city = (
    environment.generate(
        config
    )
)


# =========================================================
# INITIALIZE AGENTS
# =========================================================

agent_behavior = (
    DistrictAgentBehavior()
)


agents = (
    agent_behavior.initialize_agents(
        config,
        city,
    )
)


# =========================================================
# TEST FUNCTION
# =========================================================

def test_agent_actions(
    agent,
):

    print(
        "\n"
        + "=" * 80
    )

    print(
        f"AGENT: "
        f"{agent.agent_type.upper()}"
    )

    print(
        f"DISTRICT: "
        f"{agent.district_id}"
    )

    print(
        "=" * 80
    )


    # -----------------------------------------------------
    # Find this agent's district
    # -----------------------------------------------------

    district = next(
        district_item
        for district_item
        in city.districts
        if (
            district_item.district_id
            == agent.district_id
        )
    )


    # -----------------------------------------------------
    # Current urban criteria
    # -----------------------------------------------------

    current_criteria = (
        agent_behavior
        .compute_urban_criteria(
            district,
            city,
        )
    )


    # -----------------------------------------------------
    # Current Local Performance
    # -----------------------------------------------------

    current_performance = (
        agent_behavior
        .compute_local_performance(
            agent,
            current_criteria,
            config,
        )
    )


    # -----------------------------------------------------
    # Print personality weights
    # -----------------------------------------------------

    print(
        "\nPERSONALITY WEIGHTS"
    )


    for criterion, weight in (
        agent.personality_weights.items()
    ):

        print(
            f"  {criterion}: "
            f"{weight:.3f}"
        )


    # -----------------------------------------------------
    # Print current criteria
    # -----------------------------------------------------

    print(
        "\nCURRENT URBAN CRITERIA"
    )


    for criterion, value in (
        current_criteria.items()
    ):

        print(
            f"  {criterion}: "
            f"{value:.6f}"
        )


    print(
        "\nCURRENT LOCAL PERFORMANCE"
    )

    print(
        f"  {current_performance:.6f}"
    )


    # =====================================================
    # TEST EVERY ACTION
    # =====================================================

    action_results = []


    for action_name in ACTION_BANK:

        # -------------------------------------------------
        # Select a target using the same method used
        # by the real agent.
        # -------------------------------------------------

        target_cell = (
            agent_behavior
            ._select_target_cell(
                action_name,
                district,
                city,
            )
        )


        # If the action has no valid target in this district,
        # skip it.
        if target_cell is None:

            continue


        target_coord = (
            target_cell.row,
            target_cell.col,
        )


        # -------------------------------------------------
        # Make a copy of the city.
        # The real city must not be changed during testing.
        # -------------------------------------------------

        temporary_city = (
            deepcopy(
                city
            )
        )


        # -------------------------------------------------
        # Apply the candidate action to the copied city
        # -------------------------------------------------

        environment.apply_action(
            temporary_city,
            action_name,
            [
                target_coord
            ],
        )


        # -------------------------------------------------
        # Find same district inside copied city
        # -------------------------------------------------

        temporary_district = next(
            district_item
            for district_item
            in temporary_city.districts
            if (
                district_item.district_id
                == district.district_id
            )
        )


        # -------------------------------------------------
        # Recalculate criteria after action
        # -------------------------------------------------

        new_criteria = (
            agent_behavior
            .compute_urban_criteria(
                temporary_district,
                temporary_city,
            )
        )


        # -------------------------------------------------
        # Recalculate Local Performance
        # -------------------------------------------------

        new_performance = (
            agent_behavior
            .compute_local_performance(
                agent,
                new_criteria,
                config,
            )
        )


        improvement = (
            new_performance
            - current_performance
        )


        # -------------------------------------------------
        # Save action result
        # -------------------------------------------------

        action_results.append(
            {
                "action":
                    action_name,

                "target":
                    target_coord,

                "new_performance":
                    new_performance,

                "improvement":
                    improvement,

                "criteria":
                    new_criteria,
            }
        )


    # =====================================================
    # SORT ACTIONS
    # =====================================================

    action_results.sort(
        key=lambda result:
            result[
                "improvement"
            ],
        reverse=True,
    )


    # =====================================================
    # PRINT ALL POSITIVE ACTIONS
    # =====================================================

    positive_actions = [
        result
        for result
        in action_results
        if (
            result[
                "improvement"
            ] > 0
        )
    ]


    print(
        "\nPOSITIVE ACTIONS"
    )

    print(
        "Best to worst:"
    )


    if not positive_actions:

        print(
            "\n  No action improves "
            "Local Performance."
        )


    else:

        for index, result in enumerate(
            positive_actions,
            start=1,
        ):

            print(
                f"\n  {index}. "
                f"{result['action']}"
            )

            print(
                f"     Improvement: "
                f"{result['improvement']:.8f}"
            )

            print(
                f"     New Performance: "
                f"{result['new_performance']:.8f}"
            )

            print(
                f"     Target Cell: "
                f"{result['target']}"
            )


            # Show how each criterion changed.
            print(
                "     Criteria Change:"
            )


            for criterion in [
                "E",
                "P",
                "A",
                "L",
                "S",
            ]:

                before = (
                    current_criteria[
                        criterion
                    ]
                )

                after = (
                    result[
                        "criteria"
                    ][
                        criterion
                    ]
                )

                difference = (
                    after
                    - before
                )


                print(
                    f"       "
                    f"{criterion}: "
                    f"{before:.6f}"
                    f" -> "
                    f"{after:.6f}"
                    f" "
                    f"({difference:+.6f})"
                )


    # =====================================================
    # ASK REAL select_action() WHAT IT WOULD CHOOSE
    # =====================================================

    selected_action = (
        agent_behavior
        .select_action(
            agent,
            district,
            city,
            current_performance,
            config,
            environment,
        )
    )


    print(
        "\n"
        + "-" * 80
    )


    if selected_action is None:

        print(
            "SELECTED ACTION: None"
        )


    else:

        print(
            "SELECTED ACTION: "
            f"{selected_action.action_name}"
        )

        print(
            "TARGET CELL: "
            f"{selected_action.target_cells}"
        )


    print(
        "-" * 80
    )


# =========================================================
# RUN TEST
# =========================================================

print(
    "\n"
    + "=" * 80
)

print(
    "AGENT ACTION PREFERENCE TEST"
)

print(
    "=" * 80
)

print(
    "\nTesting:"
)

print(
    "  - Economic Growth"
)

print(
    "  - Residential Wellbeing"
)

print(
    "  - Mobility Oriented"
)

print(
    "  - Green"
)

print(
    "  - Industrial Productivity"
)

print(
    "\nalpha = 1.0"
)

print(
    "Only personality weights affect "
    "Local Performance in this test."
)


for agent in agents:

    if (
        agent.agent_type
        in TEST_TYPES
    ):

        test_agent_actions(
            agent
        )


print(
    "\n"
    + "=" * 80
)

print(
    "TEST COMPLETE"
)

print(
    "=" * 80
)