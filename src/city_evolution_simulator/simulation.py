"""
Simulation orchestrator.

Wires the six modules together following the workflow in Section 4.1
(Figure 4.1) and the round-by-round agent/culture handoff described in
Section 4.2.4.5 and Algorithm 1 (Section 4.2.5):

    User Input -> Simulation Initialization -> Agent Interaction ->
    Belief Space Update -> Behavior Update -> District Planning Actions ->
    City State Update -> Repeat for Multiple Iterations -> Results Visualization

This file only calls the abstract interfaces - no simulation logic lives
here. It will run once every module's stub methods are implemented.
"""

from copy import deepcopy

from city_evolution_simulator.interfaces import (
    UserInteractionBase,
    ScenarioConfigBase,
    CityEnvironmentBase,
    AgentBehaviorBase,
    CulturalEvolutionBase,
    VisualizationBase,
    SimulationState,
)


class Simulation:
    def __init__(
        self,
        ui: UserInteractionBase,
        scenario: ScenarioConfigBase,
        environment: CityEnvironmentBase,
        agents_module: AgentBehaviorBase,
        culture: CulturalEvolutionBase,
        visualization: VisualizationBase,
        config_overrides: dict = None,
    ):
        self.ui = ui
        self.scenario = scenario
        self.environment = environment
        self.agents_module = agents_module
        self.culture = culture
        self.visualization = visualization
        self.config_overrides = config_overrides or {}

    def run(self):

        # 1. User uploads the city map
        map_source = self.ui.collect_map_input()

        # 2. Build a preliminary configuration.
        #    Agent setups are still empty because the user has not yet
        #    seen the processed city.
        config = self.scenario.build_config(
            map_source,
            [],
            self.config_overrides,
        )

        # 3. Generate the initial city:
        #    grid, districts, spatial features, and cell classifications.
        city = self.environment.generate(config)

        # 4. Show the processed initial city to the user.
        self.ui.preview_initial_map(city)

        # 5. User assigns agents and their settings after viewing the city.
        agent_setups = self.ui.collect_agent_setup(city)

        # 6. Build and validate the completed configuration.
        config = self.scenario.build_config(
            map_source,
            agent_setups,
            self.config_overrides,
        )

        self.scenario.validate(config)

        # 7. Initialize the runtime district agents.
        agents = self.agents_module.initialize_agents(
            config,
            city,
        )

        # Store simulation history.
        history = []

        initial_state = SimulationState(
            city=deepcopy(city),
            agents=deepcopy(agents),
            step=0,
        )

        history.append(initial_state)

        # 8. Main simulation loop.
        for round_num in range(1, config.max_iterations + 1):

            # A. Initial action selection.
            #
            # Each agent:
            # - evaluates its district
            # - calculates E, P, A, L, and S
            # - calculates current Local Performance
            # - finds feasible action-location combinations
            # - selects its initial action
            for agent in agents:

                district = next(
                    d
                    for d in city.districts
                    if d.district_id == agent.district_id
                )

                criteria = self.agents_module.compute_urban_criteria(
                    district,
                    city,
                )

                current_performance = (
                    self.agents_module.compute_local_performance(
                        agent,
                        criteria,
                        config,
                    )
                )

                feasible_actions = (
                    self.agents_module.get_feasible_actions(
                        district,
                        city,
                    )
                )

                agent.initial_action = (
                    self.agents_module.select_action(
                        agent,
                        district,
                        city,
                        feasible_actions,
                        current_performance,
                        config,
                        self.environment,
                    )
                )

            # B. Cultural Evolution.
            #
            # Agents interact with their neighbors.
            # Belief weights may change.
            # The method returns the IDs of agents whose beliefs changed.
            changed_agent_ids = self.culture.step(agents)

            # C. Final action selection.
            #
            # Agents whose beliefs changed reconsider their actions.
            # Unchanged agents keep their initial actions.
            for agent in agents:

                if agent.agent_id in changed_agent_ids:

                    district = next(
                        d
                        for d in city.districts
                        if d.district_id == agent.district_id
                    )

                    criteria = (
                        self.agents_module.compute_urban_criteria(
                            district,
                            city,
                        )
                    )

                    current_performance = (
                        self.agents_module.compute_local_performance(
                            agent,
                            criteria,
                            config,
                        )
                    )

                    feasible_actions = (
                        self.agents_module.get_feasible_actions(
                            district,
                            city,
                        )
                    )

                    agent.final_action = (
                        self.agents_module.select_action(
                            agent,
                            district,
                            city,
                            feasible_actions,
                            current_performance,
                            config,
                            self.environment,
                        )
                    )

                else:
                    agent.final_action = agent.initial_action

            # D. Apply the final actions to the real city.
            #
            # Agents decide what should change.
            # CityEnvironment performs the physical changes.
            for agent in agents:

                if agent.final_action is not None:

                    city = self.environment.apply_cell_changes(
                        city,
                        agent.final_action.target_cells,
                        agent.final_action.feature_changes,
                    )

            # E. Save a snapshot of this simulation round.
            state = SimulationState(
                city=deepcopy(city),
                agents=deepcopy(agents),
                step=round_num,
            )

            self.ui.on_round(state)
            history.append(state)

        # 9. Generate and display final results.
        summary = self.visualization.render_summary(history)

        self.ui.display_results(
            history[0],
            history[-1],
            summary,
        )

        return history, summary