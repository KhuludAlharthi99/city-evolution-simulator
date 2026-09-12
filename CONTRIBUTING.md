# Contributing Guide



```bash
git checkout develop
git pull
git checkout -b feature/agents-criteria-formulas
# ... work, commit ...
git push origin feature/agents-criteria-formulas
# open a Pull Request into develop
```

## Module ownership

| Module | Folder | Report section | Owner |
|---|---|---|---|
| User Interaction | `src/city_evolution_simulator/ui` | §4.2.1 | _assign name_ |
| Scenario Configuration | `src/city_evolution_simulator/scenario` | §4.2.2 | _assign name_ |
| City Environment Generation | `src/city_evolution_simulator/environment` | §4.2.3 | _assign name_ |
| Agent Behavior Processing | `src/city_evolution_simulator/agents` | §4.2.4 | _assign name_ |
| Cultural Evolution | `src/city_evolution_simulator/cultural_evolution` | §4.2.5 | _assign name_ |
| Result Visualization | `src/city_evolution_simulator/visualization` | §4.2.6, §5.3.1 | _assign name_ |

Agent Behavior (§4.2.4) is the largest module — five sub-formulas, action
selection, and the action bank mapping. Consider whether it needs two
people, or split it further (e.g. one person on the E/P/A/L/S formulas,
another on action selection + the action bank).

## Rules to avoid conflicts

1. **Stay in your folder.** Need something from another module? Call its
   interface method (from `interfaces.py`), don't reach into its
   internals.
2. **`interfaces.py` changes are a team decision.** Every method's
   docstring is tied to a specific report section/table/equation — if you
   think a signature needs to change, confirm it still matches what your
   report says before opening a PR, and get sign-off from anyone else
   whose module depends on it.
3. **Don't fill in another module's stub "to make it work."** If your
   module needs something from Environment or Agents that isn't
   implemented yet, use a small local fake/mock in your own tests instead
   of writing their logic for them — otherwise ownership gets muddy and
   your report's contribution section stops matching the code.

## Commit messages

```
agents: implement Economic Value formula (Section 4.2.4.1a)
culture: implement belief-space influence update (Algorithm 1, step 5)
viz: implement Spatial Clustering Index (Section 5.3.1)
```

## Local dev loop

```bash
pip install -r requirements.txt
pip install pytest black flake8

black src tests
flake8 src tests

pytest tests/test_<your_module>.py -v
```

## Definition of done (per module)

- [ ] Every method in your assigned `*Base` class is implemented (no
      `NotImplementedError` left)
- [ ] Implementation matches the report section/formula/table cited in
      that method's docstring — if you deviate, note why in your report
- [ ] Unit tests replace the `TODO`s in `tests/test_<module>.py` and pass
- [ ] Docstrings on public classes/functions
- [ ] No hardcoded values that should come from `ScenarioConfig` or the
      `config/*.yaml` reference data
