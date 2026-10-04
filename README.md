# City Evolution Simulator

A multi-agent simulation tool for exploring how cities can change over time based on different urban planning scenarios.

## Overview

City Evolution Simulator is a simulation tool that represents a city as a grid divided into different districts. Each district has an agent that makes planning decisions based on the conditions of its district and its preferences.

The simulator also includes cultural evolution, where agents interact with each other and update their behaviors over time. The simulation runs for multiple iterations, allowing the city and agent decisions to change throughout the process.

## Features

- Grid-based representation of the city.
- District-based agents with different preferences.
- Adaptive planning decisions based on local urban conditions.
- Cultural evolution through social interaction between neighboring agents.
- Different urban planning actions.
- Simulation of city changes over multiple iterations.
- Visualization of the initial and final city states.
- Simulation metrics and results.

## System Components

The system is divided into six main components:

| Component | Description |
|---|---|
| User Interaction | Handles user inputs, simulation settings, and displaying the results. |
| Scenario Configuration | Manages the simulation settings and agent configurations. |
| City Environment Generation | Creates the city grid, districts, and land-use types, and updates the city during the simulation. |
| Agent Behavior Processing | Creates the agents, evaluates their local conditions, and selects planning actions. |
| Cultural Evolution | Handles interactions between agents and updates their strategies using the influence and resistance algorithm. |
| Result Visualization | Displays the simulation results, including the initial and final city maps and metrics. |

## Simulation Workflow

The simulation follows these main steps:

1. The user provides the city map and simulation settings.
2. The city grid, districts, and agents are initialized.
3. Each agent evaluates its district and selects an initial planning action.
4. Agents interact with neighboring agents through the cultural evolution module.
5. Agents update their strategies based on the interactions and select their final planning actions.
6. The city state is updated and the process is repeated for multiple iterations.
7. The final city state and simulation results are presented through visualizations.

## Project Structure

text
city-evolution-simulator/
├── config/
│   ├── action_bank.yaml
│   ├── agent_personas.yaml
│   └── default_config.yaml
│
├── demos/
│
├── docs/
│   └── architecture.md
│
├── src/
│   └── city_evolution_simulator/
│       ├── agents/
│       │   └── agent_behavior.py
│       ├── cultural_evolution/
│       │   └── cultural_evolution.py
│       ├── environment/
│       │   └── city_generator.py
│       ├── scenario/
│       │   └── scenario_config.py
│       ├── ui/
│       │   └── interface.py
│       ├── visualization/
│       │   └── visualizer.py
│       ├── interfaces.py
│       └── simulation.py
│
├── tests/
│   ├── conftest.py
│   ├── test_agents.py
│   ├── test_culture.py
│   ├── test_environment.py
│   ├── test_scenario.py
│   ├── test_ui.py
│   └── test_visualization.py
│
├── main.py
├── requirements.txt
├── CONTRIBUTING.md
├── LICENSE
└── README.md


The project is separated into different modules based on their responsibilities. The shared data structures and interfaces are defined in interfaces.py, while simulation.py connects the main components and controls the simulation workflow.

## Configuration

The config/ folder contains the main configuration files:

- default_config.yaml — contains the default simulation settings.
- agent_personas.yaml — contains the agent personas and their criteria weights.
- action_bank.yaml — contains the available planning actions and their cell-cost ranges.

## Technologies

The project is developed using Python and the following libraries:

- NumPy
- Pandas
- Matplotlib
- PyYAML
- Pytest
- OSMnx 


## Installation


bash
git clone <repository-url>
cd city-evolution-simulator
python -m venv venv

*Windows:*

bash
venv\Scripts\activate

*macOS/Linux:*

bash
source venv/bin/activate


Install the required packages:

bash
pip install -r requirements.txt


## Running the Simulation

The main entry point of the project is main.py.

To run the simulator:

bash
python main.py --config config/default_config.yaml


You can also override the number of iterations or the random seed:

bash
python main.py --config config/default_config.yaml --iterations 30 --seed 42


Available options:

- --config — path to the configuration file.
- --iterations — sets the maximum number of simulation iterations.
- --seed — sets the random seed.

## Testing

Tests are included for the main components of the system, including:

- Agent behavior
- Cultural evolution
- City environment
- Scenario configuration
- User interface
- Visualization

To run all tests:

bash
pytest


To run the tests for a specific module:

bash
pytest tests/test_agents.py -v


## License

See the LICENSE file for licensing information.
