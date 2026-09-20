"""
User Interaction module.
Owner: _assign name_

Implements the three-screen flow from the report prototypes:
  1) Upload Map               (Figure 4.7)
  2) Agent Configuration      (Figure 4.8)
  3) Results                  (Figure 4.9)

See UserInteractionBase in interfaces.py for the exact contract each method
must satisfy - method docstrings there point to the report section for each
screen. Implement your own front end here (CLI, web form, notebook widget,
etc.) - the rest of the system only calls the methods below.
"""

from city_evolution_simulator.interfaces import CityState, UserInteractionBase, SimulationState, AgentSetup


class CityUserInteraction(UserInteractionBase):
    def __init__(self):
        pass

    def collect_map_input(self) -> str:
        # See UserInteractionBase.collect_map_input (Section 4.2.1, Figure 4.7)
        raise NotImplementedError

    def preview_initial_map(self, city: CityState ) -> None:
        # See UserInteractionBase.preview_initial_map (Section 4.2.1, Figure 4.7)
        raise NotImplementedError

    def collect_agent_setup(self, city: CityState) -> list[AgentSetup]:
        # See UserInteractionBase.collect_agent_setup (Section 4.2.2, Figure 4.8)
        raise NotImplementedError


    def on_round(self, state: SimulationState) -> None:
        # See UserInteractionBase.on_round
        raise NotImplementedError

    def display_results(self, initial_state: SimulationState, final_state: SimulationState,
                         summary: dict) -> None:
        # See UserInteractionBase.display_results (Section 4.2.6, Figure 4.9)
        raise NotImplementedError
