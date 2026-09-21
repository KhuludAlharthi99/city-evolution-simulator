# Contributing Guide

This guide defines the workflow used by the City Evolution Simulator team.
Its purpose is to keep development organized, reduce merge conflicts, and
make sure each project component remains consistent with the project report.

## Development Workflow

Do not work directly on the `main` branch.

For every new task:

```bash
git switch main
git pull origin main

git switch -c <branch-name>

# ... implement and test your work ...

git add .
git commit -m "<module>: <short description>"
git push -u origin <branch-name>
```

After pushing the branch, open a Pull Request into `main`.

The workflow is:

```text
main
  ↓
create a task branch
  ↓
implement the assigned task
  ↓
test the changes
  ↓
commit and push
  ↓
open Pull Request into main
  ↓
review
  ↓
merge into main
```

Do not merge unfinished or untested work into `main`.

## Branch Naming

Use short and descriptive branch names.

Examples:

```text
feature/environment-grid
feature/environment-land-use
feature/agents-actions
feature/cultural-evolution
feature/scenario-config
feature/ui
feature/visualization

docs/contributing-guide

fix/<short-description>
```

A branch should normally contain one clear task or closely related group
of changes.

## Module Ownership

| Module | Folder | Report Section | Owner |
|---|---|---|---|
| User Interaction | `src/city_evolution_simulator/ui` | §4.2.1 | TBD |
| Scenario Configuration | `src/city_evolution_simulator/scenario` | §4.2.2 | TBD |
| City Environment Generation | `src/city_evolution_simulator/environment` | §4.2.3 | Shouq Alharthi + Nouf Ali Alsherbi |
| Agent Behavior Processing | `src/city_evolution_simulator/agents` | §4.2.4 | TBD |
| Cultural Evolution | `src/city_evolution_simulator/cultural_evolution` | §4.2.5 | TBD |
| Result Visualization | `src/city_evolution_simulator/visualization` | §4.2.6, §5.3.1 | TBD |
| Contributing Guide | `CONTRIBUTING.md` | Team Workflow | Shouq Alharthi + Nouf Ali Alsherbi |

The remaining `TBD` ownership fields should be updated after the team
confirms the final responsibility of each member.

Agent Behavior (§4.2.4) is the largest implementation module. It includes
the five urban-criteria calculations, local performance calculation,
action selection, and action-bank behavior. Work inside this module may
be divided between multiple members if needed.

## Rules to Avoid Conflicts

1. **Stay in your assigned module.**

   Each member should normally modify only the files related to their
   assigned component.

   If your module needs functionality from another module, use the shared
   interfaces defined in `interfaces.py` rather than directly modifying
   another member's implementation.

2. **Changes to `interfaces.py` require team agreement.**

   `interfaces.py` defines the shared data structures and method
   contracts used by all modules.

   Do not change a method signature, shared data structure, or abstract
   interface without discussing the change with the team first.

3. **Do not implement another module's unfinished code just to make your
   module run.**

   If another component is not implemented yet, use an appropriate mock
   or temporary test object inside your own tests.

4. **Keep shared configuration centralized.**

   Values already defined in `ScenarioConfig` or `config/*.yaml` should
   not be duplicated or hardcoded inside individual modules.

5. **Keep each Pull Request focused.**

   A Pull Request should contain only the changes required for its task.
   Avoid unrelated formatting or modifications to other modules.

6. **Update your branch before major integration work.**

   Make sure your work is based on the latest approved version of
   `main` before final integration.

## Shared Files

The following files affect several modules and should be changed
carefully:

```text
src/city_evolution_simulator/interfaces.py
src/city_evolution_simulator/simulation.py
config/default_config.yaml
config/agent_personas.yaml
config/action_bank.yaml
requirements.txt
```

Changes to shared interfaces, configuration structure, or orchestration
logic should be communicated to the team before merging.

## Commit Messages

Commit messages should briefly describe what was changed.

Examples:

```text
environment: implement city grid generation (Section 4.2.3)
environment: add fallback land-use classification (Table 4.1)
agents: implement Economic Value formula (Section 4.2.4)
culture: implement belief-space influence update (Algorithm 1)
viz: implement Spatial Clustering Index (Section 5.3.1)
docs: update contributing workflow
fix: correct environment validation
```

Avoid unclear messages such as:

```text
update
changes
fix stuff
final
test
```

## Local Development

Install the project requirements:

```bash
python -m pip install -r requirements.txt
```

Install the development tools if they are not already installed:

```bash
python -m pip install black flake8
```

Format and check the code:

```bash
black src tests
flake8 src tests
```

Run the test file for the module you are developing:

```bash
pytest tests/test_<your_module>.py -v
```

Examples:

```bash
pytest tests/test_environment.py -v
pytest tests/test_agents.py -v
pytest tests/test_culture.py -v
pytest tests/test_scenario.py -v
pytest tests/test_ui.py -v
pytest tests/test_visualization.py -v
```

## Pull Request Checklist

Before opening a Pull Request, confirm that:

- The Pull Request targets `main`.
- The branch contains only the intended task.
- The implementation follows the relevant project-report section.
- Relevant module tests have been run.
- No unnecessary changes were made to another module.
- Changes to shared interfaces were discussed with the team.
- Public classes and functions have clear docstrings.
- Configuration values are not unnecessarily hardcoded.
- The Pull Request title clearly describes the change.

## Definition of Done

A module or task is considered complete when:

- Every required method for the assigned task is implemented.
- No required `NotImplementedError` remains in the completed functionality.
- The implementation follows the corresponding report section, formula,
  algorithm, or table.
- Relevant unit tests are implemented and pass.
- Public classes and functions contain appropriate docstrings.
- Shared configuration values come from `ScenarioConfig` or
  `config/*.yaml` when applicable.
- The work has been committed to a separate branch.
- A Pull Request has been reviewed before merging into `main`.

## Important

The project report is the main reference for system behavior.

If the implementation requires a change that conflicts with the report,
the team should discuss and document the decision before merging the
change.
