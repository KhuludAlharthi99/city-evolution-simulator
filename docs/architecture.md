# System Architecture



## Data flow per round 

```
Simulation.run():
  map_source   = ui.collect_map_input()                      
  agent_setups = ui.collect_agent_setup()                   
  config       = scenario.build_config(map_source, agent_setups, overrides)
  scenario.validate(config)

  city   = environment.generate(config)                       
  agents = agents_module.initialize_agents(config, city)       

  for round in range(config.max_iterations):                  
      for agent in agents:
          district.state = agents_module.compute_district_state(district, city)   
          action = agents_module.select_action(agent, district, city, config)     
          if action:
              city = agents_module.apply_action(action, agent, district, city)

      agents = culture.step(agents, city, config)              

  summary = visualization.render_summary(history)              
  ui.display_results(history[0], history[-1], summary)         
```

## Shared data contracts (`interfaces.py`)

- `ScenarioConfig` — run parameters: map source, grid size, district
  count, `alpha`, `max_iterations`, and the list of `AgentSetup` entries.
- `AgentSetup` — one user-configured agent: persona type, district,
  influence rate, resistance rate, optional criteria overrides.
- `Cell` — one grid cell: land-use type + raw spatial features.
- `District` — a group of cells + its computed criteria vector
  `state = {E, P, A, L, S}` .
- `DistrictAgent` — one of the five agents: fixed `personality_weights`
   vs. mutable `belief_weights` (the "belief space").
- `CityState` / `SimulationState` — full snapshots passed between modules.

## Component responsibilities

### 1. User Interaction 
Three screens per the prototypes: Upload Map , Agent
Configuration, and Results . Whatever front end you
build (web form, CLI, notebook), it must produce a map source string and a
`list[AgentSetup]`, and be able to render the final before/after maps and
metrics.

### 2. Scenario Configuration 
Combines the three input categories, map input,
agent behavior inputs, cultural evolution inputs into one validated
`ScenarioConfig`. This is the single source of truth for parameters; no
other module should hardcode a value that belongs here.

### 3. City Environment Generation 
Builds the grid, partitions it into districts, and classifies land-use via
the two-stage process: OSM tags first, then the Table 4.1 fallback scoring
model for cells without OSM data.

### 4. Agent Behavior Processing 
The core planning logic, in five parts:
criteria computation (E/P/A/L/S formulas), agent characterization
, local performance (`alpha`-blended weights), action
proposal (action bank + argmax selection), and the handoff to
cultural evolution.

### 5. Cultural Evolution 
The belief-space influence/resistance mechanism from Alharthi et al. [18]:
neighboring agents with higher influence shift a district agent's belief
weights; the agent's own resistance rate determines whether that shift
actually changes its next action.

### 6. Result Visualization 
Before/after land-use maps (color scheme), the Spatial
Clustering Index, Land-Use Distribution Change , and the
agent-level Diversity/Convergence metrics (Euclidean distance between
belief weight vectors).

## Extending the template

1. Implement your class in your module's folder, subclassing the matching
   `*Base` interface from `interfaces.py`.
2. Keep the method signatures — they're what `simulation.py` calls.
3. Replace the `TODO`s in your `tests/test_<module>.py` with real
   assertions once you know your implementation's expected behavior.

No other file needs to change unless the team agrees a shared interface
itself needs to evolve.
