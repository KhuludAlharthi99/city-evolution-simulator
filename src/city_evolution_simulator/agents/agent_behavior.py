"""
Agent Behavior Processing module.

This module controls the behavior of district agents in the city simulation.

Each agent:
1) Evaluates its district based on urban criteria.
2) Calculates its local performance.
3) Finds possible actions.
4) Selects the most suitable action.
5) Updates its behavior based on cultural evolution.

The agent's behavior is influenced by its belief weights and the
current state of its district.
"""

from typing import Optional

from city_evolution_simulator.interfaces import (
    AgentBehaviorBase,
    DistrictAgent,
    District,
    CityState,
    ScenarioConfig,
    ActionChoice,
    CityEnvironmentBase,
)


class DistrictAgentBehavior(AgentBehaviorBase):

    def initialize_agents(
        self, config: ScenarioConfig, city: CityState
    ) -> list[DistrictAgent]:
        """Create and initialize the district agents."""
        raise NotImplementedError

    def compute_urban_criteria(
        self, district: District, city: CityState
    ) -> dict[str, float]:
        """Evaluate the district using urban criteria."""
        raise NotImplementedError

    def compute_local_performance(
        self,
        agent: DistrictAgent,
        criteria: dict[str, float],
        config: ScenarioConfig
    ) -> float:
        """Calculate how well the agent is performing locally."""
        raise NotImplementedError

    def get_feasible_actions(
        self, district: District, city: CityState
    ) -> list[ActionChoice]:
        """Return actions that the agent can perform in its district."""
        raise NotImplementedError

    def select_action(
        self,
        agent: DistrictAgent,
        district: District,
        city: CityState,
        feasible_actions: list[ActionChoice],
        current_performance: float,
        config: ScenarioConfig,
        environment: CityEnvironmentBase,
    ) -> Optional[ActionChoice]:
        """Select an action based on the agent's beliefs and performance."""
        raise NotImplementedError
