"""
Simulation orchestrator.

Runs the real simulation after ScenarioConfig has already been built
and validated by the Scenario Configuration module.

The frontend/API is responsible for collecting user input.
This class only coordinates:
City Environment -> Agents -> Cultural Evolution -> City Update -> Results.
"""

from copy import deepcopy

from city_evolution_simulator.interfaces import (
    ScenarioConfig,
    CityState,
    CityEnvironmentBase,
    AgentBehaviorBase,
    CulturalEvolutionBase,
    VisualizationBase,
    SimulationState,
)


class Simulation:
    def __init__(
        self,
        environment: CityEnvironmentBase,
        agents_module: AgentBehaviorBase,
        culture: CulturalEvolutionBase,
        visualization: VisualizationBase,
    ):
        self.environment = environment
        self.agents_module = agents_module
        self.culture = culture
        self.visualization = visualization

    def run(
        self,
        config: ScenarioConfig,
        city: CityState | None = None,
    ):
        """Run the complete simulation and return history + results."""

        if city is None:
            city = self.environment.generate(config)

        agents = self.agents_module.initialize_agents(
            config,
            city,
        )

        history = [
            SimulationState(
                city=deepcopy(city),
                agents=deepcopy(agents),
                step=0,
            )
        ]

        for step in range(1, config.max_iterations + 1):

            # A. Initial action selection
            for agent in agents:
                district = next(
                    district
                    for district in city.districts
                    if district.district_id == agent.district_id
                )

                criteria = self.agents_module.compute_urban_criteria(
                    district,
                    city,
                )

                performance = self.agents_module.compute_local_performance(
                    agent,
                    criteria,
                    config,
                )

                agent.initial_action = self.agents_module.select_action(
                    agent,
                    district,
                    city,
                    performance,
                    config,
                    self.environment,
                )

                agent.final_action = agent.initial_action

            # B. Cultural evolution
            changed_agent_ids = self.culture.step(
                agents
            )

            # C. Changed agents reconsider action
            for agent in agents:
                if agent.agent_id not in changed_agent_ids:
                    continue

                district = next(
                    district
                    for district in city.districts
                    if district.district_id == agent.district_id
                )

                criteria = self.agents_module.compute_urban_criteria(
                    district,
                    city,
                )

                performance = self.agents_module.compute_local_performance(
                    agent,
                    criteria,
                    config,
                )

                agent.final_action = self.agents_module.select_action(
                    agent,
                    district,
                    city,
                    performance,
                    config,
                    self.environment,
                )

            # D. Apply final actions
            for agent in agents:
                action = agent.final_action

                if action is None:
                    continue

                self.environment.apply_action(
                    city,
                    action.action_name,
                    action.target_cells,
                )

            # E. Save round
            history.append(
                SimulationState(
                    city=deepcopy(city),
                    agents=deepcopy(agents),
                    step=step,
                )
            )

        results = self.visualization.render_summary(
            history,
            self.environment,
        )

        return history, results