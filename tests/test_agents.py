"""
Tests for the Agent Behavior Processing module.

Fill in assertions once DistrictAgentBehavior's methods are implemented.
Cover, at minimum, one test per method in AgentBehaviorBase.
"""

import pytest
from city_evolution_simulator.interfaces import ScenarioConfig, AgentSetup, AGENT_PERSONAS
from city_evolution_simulator.agents import DistrictAgentBehavior


def make_config(**kw):
    base = dict(
        grid_rows=15, grid_cols=15, num_districts=5, max_iterations=5, alpha=0.5,
        random_seed=1,
        agents=[
            AgentSetup(agent_type=p, district_id=i, influence_rate=0.5, resistance_rate=0.5)
            for i, p in enumerate(AGENT_PERSONAS)
        ],
    )
    base.update(kw)
    return ScenarioConfig(**base)


def test_initialize_agents_creates_one_per_persona():
    behavior = DistrictAgentBehavior()
    config = make_config()
    with pytest.raises(NotImplementedError):
        behavior.initialize_agents(config, city=None)

    # TODO once implemented, assert:
    #   - one DistrictAgent is created per AgentSetup in config.agents
    #   - agent.personality_weights matches the Table 4.2 row for its agent_type
    #   - agent.belief_weights starts equal to agent.personality_weights


def test_compute_district_state_returns_five_criteria():
    # TODO once implemented, build a District with known cell features and
    # assert compute_district_state returns E/P/A/L/S keys with sane values.
    pass


def test_compute_local_performance_uses_alpha_blend():
    # TODO once implemented, assert changing config.alpha changes the
    # resulting performance value in the expected direction.
    pass


def test_select_action_returns_none_when_no_improvement():
    # TODO once implemented, construct a district/city state where every
    # feasible action makes performance worse, and assert select_action
    # returns None.
    pass
