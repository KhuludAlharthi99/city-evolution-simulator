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


   