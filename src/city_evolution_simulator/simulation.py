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
        # 1. User Input (Figure 4.7, 4.8)
        map_source = self.ui.collect_map_input()
        agent_setups = self.ui.collect_agent_setup()

        # 2. Scenario Configuration
        config = self.scenario.build_config(map_source, agent_setups, self.config_overrides)
        self.scenario.validate(config)

        # 3. Simulation Initialization (Figure 4.1, step 02)
        city = self.environment.generate(config)
        agents = self.agents_module.initialize_agents(config, city)

        history = []
        initial_state = SimulationState(city=city, agents=agents, step=0)
        history.append(initial_state)

        # 4. Main loop - District Planning + Cultural Evolution
        #    (Figure 4.1 steps 03-08; Algorithm 1)
        for round_num in range(1, config.max_iterations + 1):
            # 4a. Each district agent evaluates state and proposes/executes an action
            for agent in agents:
                district = next(d for d in city.districts if d.district_id == agent.district_id)
                district.state = self.agents_module.compute_district_state(district, city)
                action = self.agents_module.select_action(agent, district, city, config)
                if action is not None:
                    city = self.agents_module.apply_action(action, agent, district, city)
                    agent.current_action = action

            # 4b. Cultural evolution - agents interact, beliefs update
            agents = self.culture.step(agents, city, config)

            state = SimulationState(city=city, agents=agents, step=round_num)
            self.ui.on_round(state)
            history.append(state)

        # 5. Result Visualization (Figure 4.9)
        summary = self.visualization.render_summary(history)
        self.ui.display_results(history[0], history[-1], summary)
        return history, summary
