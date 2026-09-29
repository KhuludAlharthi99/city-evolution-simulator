"""
Tests for the Agent Behavior Processing module.

These tests verify the public contract of DistrictAgentBehavior:
- agent initialization
- urban criteria calculation
- local performance calculation
- feasible action generation
- action selection
"""

import pytest

from city_evolution_simulator.interfaces import (
    ActionChoice,
    AgentSetup,
    Cell,
    CityState,
    District,
    DistrictAgent,
    ScenarioConfig,
    AGENT_PERSONAS,
    URBAN_CRITERIA,
)

from city_evolution_simulator.agents import DistrictAgentBehavior


def make_config(**overrides):
    """Create a simple valid ScenarioConfig for testing."""

    base = dict(
        map_source="test_map",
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

    base.update(overrides)
    return ScenarioConfig(**base)


def make_city():
    """Create a small deterministic 15x15 city divided into 5 districts."""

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


def test_initialize_agents():
    """
    initialize_agents should:
    - create one DistrictAgent per AgentSetup
    - preserve agent IDs and district IDs
    - preserve user settings
    - initialize belief_weights from personality_weights
    """

    behavior = DistrictAgentBehavior()
    config = make_config()
    city = make_city()

    agents = behavior.initialize_agents(config, city)

    assert isinstance(agents, list)
    assert len(agents) == len(config.agents)

    for setup, agent in zip(config.agents, agents):
        assert isinstance(agent, DistrictAgent)

        assert agent.agent_id == setup.agent_id
        assert agent.agent_type == setup.agent_type
        assert agent.district_id == setup.district_id

        assert agent.user_criteria_weights == setup.user_criteria_weights
        assert agent.influence_rate == setup.influence_rate
        assert agent.resistance_rate == setup.resistance_rate
        assert agent.neighbor_ids == setup.neighbor_ids

        assert set(agent.personality_weights) == set(URBAN_CRITERIA)
        assert agent.belief_weights == agent.personality_weights


def test_compute_urban_criteria():
    """
    compute_urban_criteria should:
    - return all five urban criteria
    - return numeric values
    - store the result in district.criteria
    """

    behavior = DistrictAgentBehavior()
    city = make_city()
    district = city.districts[0]

    criteria = behavior.compute_urban_criteria(district, city)

    assert isinstance(criteria, dict)
    assert set(criteria.keys()) == set(URBAN_CRITERIA)

    for criterion in URBAN_CRITERIA:
        assert isinstance(criteria[criterion], (int, float))

    assert district.criteria == criteria


def test_compute_local_performance():
    """
    compute_local_performance should use:
        Wfinal = alpha * Wagent + (1 - alpha) * Wuser

    and:
        Performance =
            wE*E - wP*P + wA*A + wL*L + wS*S
    """

    behavior = DistrictAgentBehavior()

    config = make_config(alpha=0.5)

    agent = DistrictAgent(
        agent_id=1,
        agent_type="economic_growth",
        district_id=0,
        personality_weights={
            "E": 0.5,
            "P": 0.1,
            "A": 0.2,
            "L": 0.1,
            "S": 0.1,
        },
        belief_weights={
            "E": 0.5,
            "P": 0.1,
            "A": 0.2,
            "L": 0.1,
            "S": 0.1,
        },
        user_criteria_weights={
            "E": 0.2,
            "P": 0.2,
            "A": 0.2,
            "L": 0.2,
            "S": 0.2,
        },
        influence_rate=0.5,
        resistance_rate=0.5,
        neighbor_ids=[],
    )

    criteria = {
        "E": 10.0,
        "P": 2.0,
        "A": 3.0,
        "L": 4.0,
        "S": 5.0,
    }

    performance = behavior.compute_local_performance(
        agent,
        criteria,
        config,
    )

    # Blended weights:
    # E = 0.35
    # P = 0.15
    # A = 0.20
    # L = 0.15
    # S = 0.15
    #
    # Performance = 0.35*10 - 0.15*2
    #             + 0.20*3 + 0.15*4 + 0.15*5
    expected = 5.15

    assert performance == pytest.approx(expected)


def test_get_feasible_actions():
    """
    get_feasible_actions should return a list of ActionChoice objects.

    Every returned action must:
    - have a valid action name
    - contain target cells belonging to the district
    - satisfy the cell-count requirement from the action bank
    """

    behavior = DistrictAgentBehavior()
    city = make_city()
    district = city.districts[0]

    actions = behavior.get_feasible_actions(district, city)

    assert isinstance(actions, list)

    district_cells = set(district.cell_coords)

    action_cell_ranges = {
        "Add Shop": (1, 1),
        "Build Commercial Center": (3, 5),
        "Remove Shop": (1, 1),
        "Add Residential Building": (1, 3),
        "Remove Residential Building": (1, 1),
        "Build Industrial Zone": (4, 6),
        "Remove Industrial Unit": (1, 1),
        "Add School": (2, 3),
        "Add Hospital": (3, 5),
        "Remove School": (1, 1),
        "Remove Hospital": (1, 1),
        "Add Public Transport Hub": (1, 2),
        "Expand Road Access": (2, 3),
        "Remove Road Access": (1, 1),
        "Develop Urban Park": (3, 6),
        "Create Green Corridor": (2, 4),
        "Remove Green Area": (1, 1),
    }

    for action in actions:
        assert isinstance(action, ActionChoice)

        assert action.action_name in action_cell_ranges
        assert isinstance(action.target_cells, list)
        assert isinstance(action.feature_changes, dict)

        min_cells, max_cells = action_cell_ranges[action.action_name]

        assert min_cells <= len(action.target_cells) <= max_cells

        for cell in action.target_cells:
            assert cell in district_cells


def test_select_action_returns_none_when_no_actions():
    """
    select_action should return None when there are no feasible actions.
    """

    behavior = DistrictAgentBehavior()
    config = make_config()
    city = make_city()
    district = city.districts[0]

    agent = DistrictAgent(
        agent_id=0,
        agent_type="economic_growth",
        district_id=0,
        personality_weights={
            "E": 0.5,
            "P": 0.1,
            "A": 0.2,
            "L": 0.1,
            "S": 0.1,
        },
        belief_weights={
            "E": 0.5,
            "P": 0.1,
            "A": 0.2,
            "L": 0.1,
            "S": 0.1,
        },
        user_criteria_weights={
            "E": 0.2,
            "P": 0.2,
            "A": 0.2,
            "L": 0.2,
            "S": 0.2,
        },
        influence_rate=0.5,
        resistance_rate=0.5,
        neighbor_ids=[],
    )

    result = behavior.select_action(
        agent=agent,
        district=district,
        city=city,
        feasible_actions=[],
        current_performance=1.0,
        config=config,
        environment=None,
    )

    assert result is None
def test_agents_small_demo_and_timing():
    """Print agent data and measure basic Agent Behavior execution time."""

    import time

    behavior = DistrictAgentBehavior()
    config = make_config()
    city = make_city()

    start_time = time.perf_counter()

    agents = behavior.initialize_agents(config, city)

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

        print("\n========== AGENTS DEMO ==========")
        print(f"Agent ID          : {agent.agent_id}")
        print(f"Agent type        : {agent.agent_type}")
        print(f"District          : {agent.district_id}")
        print(f"Urban Criteria    : {criteria}")
        print(f"Local Performance : {performance:.4f}")
        print(f"Feasible actions  : {len(actions)}")

    elapsed = time.perf_counter() - start_time

    print(f"\nExecution time    : {elapsed:.6f} seconds")
    print("=================================\n")

    assert len(agents) == 5
    assert elapsed >= 0
