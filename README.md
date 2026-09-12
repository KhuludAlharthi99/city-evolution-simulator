# City Evolution Simulator

A Multi-Agent Cultural Evolution Simulator for Urban Planning Scenarios.

This repo defines the exact module
boundaries, data structures, and method contracts described in the project
report, but every formula, table effect, and algorithm body is left as a
`NotImplementedError` stub for your team to implement. 



System components 

|#|Component|Package||
|-|-|-|-|
|1|User Interaction|`src/city\_evolution\_simulator/ui`||
|2|Scenario Configuration|`src/city\_evolution\_simulator/scenario`||
|3|City Environment Generation|`src/city\_evolution\_simulator/environment`||
|4|Agent Behavior Processing|`src/city\_evolution\_simulator/agents`||
|5|Cultural Evolution|`src/city\_evolution\_simulator/cultural\_evolution`||
|6|Result Visualization|`src/city\_evolution\_simulator/visualization`||

The **orchestrator** (`src/city\_evolution\_simulator/simulation.py`) wires
all six together each round, following the workflow in Figure 4.1. It only
calls the shared contracts in `interfaces.py` — as long as your class
implements its assigned abstract base class, you don't need to know how
the other five modules work internally.

```
User Input → Simulation Initialization → Agent Interaction →
Belief Space Update → Behavior Update → District Planning Actions →
City State Update → Repeat for max\_iterations → Results Visualization
```



## Where to start: `interfaces.py`

**Read `src/city\_evolution\_simulator/interfaces.py` before writing anything
else.** It contains:

* The shared data structures (`ScenarioConfig`, `Cell`, `District`,
`DistrictAgent`, `CityState`, `SimulationState`) every module reads and
writes.
* One abstract base class per component, with a docstring on every method
that names the exact report section, table, or equation it implements.

Every method currently ends in `raise NotImplementedError(...)`. Your job
is to subclass the right base class in your module's folder and replace
the stub bodies — the method **signatures** are the contract the rest of
the team depends on, so don't change them without team agreement (see
`CONTRIBUTING.md`).

## Reference data already filled in (not logic — just the report's tables)

* `config/agent\_personas.yaml` — Table 4.2's five agent persona weight
vectors (E, P, A, L, S), transcribed exactly.
* `config/action\_bank.yaml` — Table 4.3's action names, categories, and
cell-cost ranges. **The effect of each action on the criteria vector
(Δ(a)) is deliberately not included** — that's part of Agent Behavior's
design work, and should be justified in your report.
* `config/default\_config.yaml` — default `ScenarioConfig` values (grid
size, `max\_iterations = 30`, `alpha = 0.5`, etc.) from the report.

## Project layout

```
city\_evolution\_simulator/
├── main.py                          # entry point (won't run until modules are implemented)
├── config/
│   ├── default\_config.yaml
│   ├── agent\_personas.yaml          # Table 4.2 (data only)
│   └── action\_bank.yaml             # Table 4.3 (data only)
├── src/city\_evolution\_simulator/
│   ├── interfaces.py                 # READ THIS FIRST — contracts + formulas as docstrings
│   ├── simulation.py                 # orchestrator (Figure 4.1 workflow, no logic to fill in)
│   ├── ui/                           # §4.2.1
│   ├── scenario/                     # §4.2.2
│   ├── environment/                  # §4.2.3
│   ├── agents/                       # §4.2.4 (largest module)
│   ├── cultural\_evolution/           # §4.2.5, Algorithm 1
│   └── visualization/                # §4.2.6, §5.3.1
├── tests/                            # one skeleton test file per module
├── docs/
│   └── architecture.md               # data flow + report cross-reference
└── requirements.txt
```

## Getting started

```bash
git clone <your-repo-url>
cd city\_evolution\_simulator
python -m venv venv
source venv/bin/activate        # Windows: venv\\Scripts\\activate
pip install -r requirements.txt
```

Check that the skeleton wires together (it will stop at the first
`NotImplementedError`, which is expected until modules are filled in):

```bash
python main.py
```

Run your module's tests as you implement it:

```bash
pytest tests/test\_agents.py -v
```

## 

