import random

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


#Make random behavior reproducible
random.seed(42)


#Create the five district agents
agents = [
    make_agent(
        0,
        "economic_growth",
        0,
        {"E": 0.55, "P": 0.05, "A": 0.20, "L": 0.05, "S": 0.15},
        influence_rate=0.3,
        resistance_rate=0.4,
        neighbor_ids=[1],
    ),

    make_agent(
        1,
        "residential_wellbeing",
        1,
        {"E": 0.05, "P": 0.15, "A": 0.10, "L": 0.55, "S": 0.15},
        influence_rate=0.8,
        resistance_rate=0.2,
        neighbor_ids=[0, 2],
    ),

    make_agent(
        2,
        "mobility_oriented",
        2,
        {"E": 0.10, "P": 0.05, "A": 0.60, "L": 0.10, "S": 0.15},
        influence_rate=0.5,
        resistance_rate=0.5,
        neighbor_ids=[1, 3],
    ),

    make_agent(
        3,
        "green",
        3,
        {"E": 0.05, "P": 0.55, "A": 0.05, "L": 0.30, "S": 0.05},
        influence_rate=0.7,
        resistance_rate=0.3,
        neighbor_ids=[2, 4],
    ),

    make_agent(
        4,
        "industrial_productivity",
        4,
        {"E": 0.65, "P": 0.00, "A": 0.25, "L": 0.00, "S": 0.10},
        influence_rate=0.4,
        resistance_rate=0.6,
        neighbor_ids=[3],
    ),
]


culture = BeliefSpaceCulturalEvolution(
    noise_strength=0.01,
    verbose=True,
)


print("\n========== Before Cultural Evolution ==========")

for agent in agents:
    print(f"\nAgent {agent.agent_id} - {agent.agent_type}")
    print("Personality:", agent.personality_weights)
    print("Beliefs:    ", agent.belief_weights)


#Run one cultural-evolution round
changed_agents = culture.step(agents)




print("\n========== After Cultural Evolution ==========")

for agent in agents:
    print(f"\nAgent {agent.agent_id} - {agent.agent_type}")
    print(
        "Personality:",
        {
            key: round(value, 3)
            for key, value in agent.personality_weights.items()
        },
    )
    print(
        "Beliefs:    ",
        {
            key: round(value, 3)
            for key, value in agent.belief_weights.items()
        },
    )


print("\n========== Changed Agents ==========")
print(changed_agents)