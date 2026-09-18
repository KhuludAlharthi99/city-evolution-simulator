"""
Agent Behavior Processing module.

This is the largest module. It covers all five subsections:
  1) Urban criteria computation      -> compute_district_state
  2) Characterizing the agents        -> initialize_agents (Table 4.2)
  3) Local performance calculation    -> compute_local_performance
  4) Proposing an action              -> get_feasible_actions, select_action, apply_action
  5) Handoff to cultural evolution    -> handled by simulation.py calling
                                          cultural_evolution.step(), then
                                          re-running select_action with the
                                          agent's (possibly updated) belief_weights.

See AgentBehaviorBase in interfaces.py for the exact contract and formulas.
The five agent personas and their Table 4.2 weights are provided as
reference data in config/agent_personas.yaml - load them here rather than
hardcoding.
The action bank (Table 4.3: names, categories, cell-cost ranges) is
provided as reference data in config/action_bank.yaml - the *effect* of
each action (delta on E/P/A/L/S) is NOT provided; that's for you to define
and justify.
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
    def initialize_agents(self,config: ScenarioConfig,city: CityState) -> list[DistrictAgent]:
       # See AgentBehaviorBase.initialize_agents (Section 4.2.4.2, Table 4.2)
        raise NotImplementedError


    def compute_urban_criteria( self, district: District, city: CityState ) -> dict[str, float]:
       # # See AgentBehaviorBase.compute_urban_criteria
        raise NotImplementedError


    def compute_local_performance( self, agent: DistrictAgent, criteria: dict[str, float], config: ScenarioConfig) -> float:
        # See AgentBehaviorBase.compute_local_performance (Section 4.2.4.3)
        raise NotImplementedError


    def get_feasible_actions(self,district: District,city: CityState ) -> list[ActionChoice]:
        # See AgentBehaviorBase.get_feasible_actions (Section 4.2.4.4, Table 4.3)
        raise NotImplementedError


    def select_action( self, agent: DistrictAgent,district: District,city: CityState,feasible_actions: list[ActionChoice],
        current_performance: float, config: ScenarioConfig, environment: CityEnvironmentBase,) -> Optional[ActionChoice]:
     
         # See AgentBehaviorBase.select_action
        
        raise NotImplementedError
