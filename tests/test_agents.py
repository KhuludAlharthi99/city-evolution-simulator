"""
Tests for the Agent Behavior Processing module.

Fill in assertions once DistrictAgentBehavior's methods are implemented.
Cover, at minimum, one test per method in AgentBehaviorBase.
"""

import pytest

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    AgentSetup,
    AGENT_PERSONAS,
)

from city_evolution_simulator.agents import DistrictAgentBehavior


def make_config(**kw):
    """Create a simple valid ScenarioConfig for testing."""

    base = dict(
        map_source="test_map",
        grid_rows=15,
        grid_cols=15,
        num_districts=5,
        max_iterations=5,
        alpha=0.5,
        random_seed=1,

        # Dummy user settings used only for testing.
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

    base.update(kw)
    return ScenarioConfig(**base)


def test_initialize_agents_not_implemented_yet():
    """
    initialize_agents should eventually:
    - create one DistrictAgent for every AgentSetup
    - assign the correct persona and district
    - load the predefined personality weights
    - initialize belief_weights equal to personality_weights
    - store the user's preferences, influence/resistance rates,
      and neighboring agents
    """

    behavior = DistrictAgentBehavior()
    config = make_config()

    with pytest.raises(NotImplementedError):
        behavior.initialize_agents(
            config,
            city=None,
        )


def test_compute_urban_criteria_not_implemented_yet():
    """
    compute_urban_criteria should eventually:
    - use the cells and spatial features of a district
    - calculate E, P, A, L, and S
    - store the resulting values in district.criteria
    - return the criteria dictionary
    """

    behavior = DistrictAgentBehavior()

    with pytest.raises(NotImplementedError):
        behavior.compute_urban_criteria(
            district=None,
            city=None,
        )


def test_compute_local_performance_not_implemented_yet():
    """
    compute_local_performance should eventually:
    - combine belief_weights and user preference weights using alpha
    - calculate Local Performance using E, P, A, L, and S
    - use the current belief_weights, which may change after
      cultural evolution
    """

    behavior = DistrictAgentBehavior()
    config = make_config()

    with pytest.raises(NotImplementedError):
        behavior.compute_local_performance(
            agent=None,
            criteria={
                "E": 0.0,
                "P": 0.0,
                "A": 0.0,
                "L": 0.0,
                "S": 0.0,
            },
            config=config,
        )


def test_get_feasible_actions_not_implemented_yet():
    """
    get_feasible_actions should eventually:
    - check the action bank
    - determine which actions can currently be performed
    - determine valid target cell(s) for each action
    - return the feasible action-location combinations as ActionChoice objects
    """

    behavior = DistrictAgentBehavior()

    with pytest.raises(NotImplementedError):
        behavior.get_feasible_actions(
            district=None,
            city=None,
        )


def test_select_action_not_implemented_yet():
    """
    select_action should eventually:
    - test every feasible action-location combination
    - use a temporary copy of the city for each candidate
    - use CityEnvironment to apply temporary feature changes
      and reclassify affected cells
    - recalculate urban criteria and Local Performance
    - return the ActionChoice with the highest improvement
    - return None if no action improves the current performance
    """

    behavior = DistrictAgentBehavior()
    config = make_config()

    with pytest.raises(NotImplementedError):
        behavior.select_action(
            agent=None,
            district=None,
            city=None,
            feasible_actions=[],
            current_performance=0.0,
            config=config,
            environment=None,
        )
