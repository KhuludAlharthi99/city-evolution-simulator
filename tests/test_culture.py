"""
Tests for the Cultural Evolution module.

Tests:
- neighbor selection
- cultural influence
- resistance/personality update
- no repeated pair in one round
- multiple interactions for one agent
- changed agent IDs returned by step()
"""

import pytest

from city_evolution_simulator.interfaces import DistrictAgent
from city_evolution_simulator.cultural_evolution import (
    BeliefSpaceCulturalEvolution,
)


def make_agent(
    agent_id,
    agent_type,
    district_id,
    personality_weights,
    influence_rate,
    resistance_rate,
    neighbor_ids,
):
    """Create a DistrictAgent for testing."""

    return DistrictAgent(
        agent_id=agent_id,
        agent_type=agent_type,
        district_id=district_id,
        personality_weights=personality_weights.copy(),
        belief_weights=personality_weights.copy(),
        user_criteria_weights={
            "E": 0.2,
            "P": 0.2,
            "A": 0.2,
            "L": 0.2,
            "S": 0.2,
        },
        influence_rate=influence_rate,
        resistance_rate=resistance_rate,
        neighbor_ids=neighbor_ids,
    )


def test_get_neighbors_returns_only_neighbors():
    culture = BeliefSpaceCulturalEvolution()

    agent0 = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.5,
        0.5,
        [1],
    )

    agent1 = make_agent(
        1,
        "green",
        1,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        0.5,
        0.5,
        [0, 2],
    )

    agent2 = make_agent(
        2,
        "mobility",
        2,
        {"E": 0.10, "P": 0.05, "A": 0.60, "L": 0.10, "S": 0.15},
        0.5,
        0.5,
        [1],
    )

    neighbors = culture.get_neighbors(
        agent0,
        [agent0, agent1, agent2],
    )

    assert len(neighbors) == 1
    assert neighbors[0].agent_id == 1


def test_apply_influence_updates_belief_weights(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.3,
        0.5,
        [1],
    )

    neighbor = make_agent(
        1,
        "green",
        1,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        0.8,
        0.2,
        [0],
    )

    # Always allow influence to occur.
    monkeypatch.setattr(
        "random.random",
        lambda: 0.0,
    )

    # Remove noise so the expected values are predictable.
    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    new_beliefs = culture.apply_influence(
        agent,
        [neighbor],
    )

    # influence probability:
    # 0.8 * (1 - 0.3) = 0.56

    assert new_beliefs["E"] == pytest.approx(0.27)
    assert new_beliefs["P"] == pytest.approx(0.33)
    assert new_beliefs["A"] == pytest.approx(0.116)
    assert new_beliefs["L"] == pytest.approx(0.19)
    assert new_beliefs["S"] == pytest.approx(0.094)

    # Weights must remain normalized.
    assert sum(new_beliefs.values()) == pytest.approx(1.0)


def test_apply_resistance_updates_personality(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.5,
        0.5,
        [1],
    )

    new_beliefs = {
        "E": 0.05,
        "P": 0.55,
        "A": 0.05,
        "L": 0.30,
        "S": 0.05,
    }

    # Remove random noise.
    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    changed = culture.apply_resistance(
        agent,
        new_beliefs,
    )

    # resistance = 0.5
    # update weight = 1 - 0.5 = 0.5
    #
    # personality therefore moves halfway
    # toward the belief space.

    assert changed is True

    assert agent.personality_weights["E"] == pytest.approx(0.30)
    assert agent.personality_weights["P"] == pytest.approx(0.30)
    assert agent.personality_weights["A"] == pytest.approx(0.125)
    assert agent.personality_weights["L"] == pytest.approx(0.175)
    assert agent.personality_weights["S"] == pytest.approx(0.10)

    assert sum(
        agent.personality_weights.values()
    ) == pytest.approx(1.0)


def test_full_resistance_keeps_personality(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.5,
        1.0,
        [1],
    )

    old_personality = agent.personality_weights.copy()

    new_beliefs = {
        "E": 0.05,
        "P": 0.55,
        "A": 0.05,
        "L": 0.30,
        "S": 0.05,
    }

    # Remove noise so resistance=1 produces no change.
    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    changed = culture.apply_resistance(
        agent,
        new_beliefs,
    )

    assert changed is False
    assert agent.personality_weights == old_personality


def test_step_does_not_repeat_same_pair(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent0 = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.7,
        0.2,
        [1],
    )

    agent1 = make_agent(
        1,
        "green",
        1,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        0.6,
        0.2,
        [0],
    )

    # Keep interaction order unchanged.
    monkeypatch.setattr(
        "random.shuffle",
        lambda x: None,
    )

    # Always allow influence.
    monkeypatch.setattr(
        "random.random",
        lambda: 0.0,
    )

    # Remove noise.
    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    culture.step(
        [agent0, agent1]
    )

    # Even though both agents get a chance to initiate,
    # pair 0-1 should only appear once.
    assert len(culture.social_transmission) == 1


def test_step_allows_multiple_different_interactions(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent0 = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.7,
        0.2,
        [1],
    )

    agent1 = make_agent(
        1,
        "green",
        1,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        0.6,
        0.2,
        [0, 2],
    )

    agent2 = make_agent(
        2,
        "mobility",
        2,
        {"E": 0.10, "P": 0.05, "A": 0.60, "L": 0.10, "S": 0.15},
        0.5,
        0.2,
        [1],
    )

    # Process agents in order 0, 1, 2.
    monkeypatch.setattr(
        "random.shuffle",
        lambda x: None,
    )

    monkeypatch.setattr(
        "random.random",
        lambda: 0.0,
    )

    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    culture.step(
        [agent0, agent1, agent2]
    )

    # Expected interaction structure:
    #
    # Agent 0 -> Agent 1
    # Agent 1 -> Agent 2
    #
    # Therefore Agent 1 participates twice,
    # but each pair appears only once.

    assert len(culture.social_transmission) == 2

    pairs = [
        frozenset(pair)
        for pair in culture.social_transmission
    ]

    assert frozenset({0, 1}) in pairs
    assert frozenset({1, 2}) in pairs


def test_step_returns_agents_whose_personality_changed(monkeypatch):
    culture = BeliefSpaceCulturalEvolution()

    agent0 = make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        0.7,
        0.2,
        [1],
    )

    agent1 = make_agent(
        1,
        "green",
        1,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        0.6,
        0.2,
        [0],
    )

    monkeypatch.setattr(
        "random.shuffle",
        lambda x: None,
    )

    monkeypatch.setattr(
        "random.random",
        lambda: 0.0,
    )

    monkeypatch.setattr(
        "random.gauss",
        lambda mean, std: 0.0,
    )

    changed_agent_ids = culture.step(
        [agent0, agent1]
    )

    # Main and reverse influence both occur because
    # random.random() always returns 0.
    #
    # Both agents should therefore have their beliefs
    # and personalities changed.
    assert set(changed_agent_ids) == {0, 1}