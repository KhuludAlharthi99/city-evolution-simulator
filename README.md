# City Evolution Simulator

A multi-agent simulation tool for exploring how cities can change over time based on different urban planning scenarios.

## Overview

City Evolution Simulator is a simulation tool that represents a city as a grid divided into different districts. Each district has an agent that makes planning decisions based on the conditions of its district and its preferences.

The simulator also includes cultural evolution, where agents interact with each other and update their behaviors over time. The simulation runs for multiple iterations, allowing the city and agent decisions to change throughout the process.

The application provides a web-based interface where users can upload a city map, configure agents and urban criteria, run the simulation, and view the results through maps and visualizations.

## Features

- Grid-based representation of the city.
- District-based agents with different preferences.
- Adaptive planning decisions based on local urban conditions.
- Agent configuration with customizable influence and resistance rates.
- Cultural evolution through social interaction between neighboring agents.
- Different urban planning actions.
- Simulation of city changes over multiple iterations.
- Visualization of the initial and final city states.
- Simulation metrics and results.

## System Components

The system is divided into six main components:

| Component | Description |
|---|---|
| User Interaction | Handles user interaction through the frontend, including map upload, agent configuration, scenario settings, simulation execution, and result display. |
| Scenario Configuration | Manages the simulation settings and agent configurations. |
| City Environment Generation | Creates the city grid, districts, and land-use types, and updates the city during the simulation. |
| Agent Behavior Processing | Creates the agents, evaluates their local conditions, and selects planning actions. |
| Cultural Evolution | Handles interactions between agents and updates their strategies using the influence and resistance algorithm. |
| Result Visualization | Displays the simulation results, including the initial and final city maps and metrics. |

## Simulation Workflow

The simulation follows these main steps:

1. The user uploads a city map, configures agents and urban criteria, and defines the simulation settings.
2. The city grid, districts, and agents are initialized.
3. Each agent evaluates its district and selects an initial planning action.
4. Agents interact with neighboring agents through the cultural evolution module.
5. Agents update their strategies based on the interactions and select their final planning actions.
6. The city state is updated and the process is repeated for multiple iterations.
7. The final city state and simulation results are presented through visualizations.

## Project Structure

```
city-evolution-simulator/
│
├── config/
│   ├── action_bank.yaml
│   ├── agent_personas.yaml
│   └── default_config.yaml
│
├── data/
│   ├── ui_uploads/
│   └── taif_map.osm
│
├── demos/
│   ├── test_simulation.py
│   ├── test_simulation_with_evaluation.py
│   └── test_agents_action_preferences.py
│
├── docs/
│   └── architecture.md
│
├── evaluation/
│   ├── computational_performance.py
│   └── memory_usage_tracker.py
│
├── src/
│   └── city_evolution_simulator/
│       │
│       ├── agents/
│       │   ├── agent_behavior.py
│       │   └── urban_criteria.py
│       │
│       ├── cultural_evolution/
│       │   └── cultural_evolution.py
│       │
│       ├── environment/
│       │   ├── city_generator.py
│       │   └── land_use_classifier.py
│       │
│       ├── scenario/
│       │   └── scenario_config.py
│       │
│       ├── user_interaction/
│       │   └── frontend/
│       │       ├── api.js
│       │       ├── App.css
│       │       └── App.jsx
│       │
│       ├── visualization/
│       │   └── visualizer.py
│       │
│       ├── interfaces.py
│       └── simulation.py
│
├── api_server.py
├── main.py
├── requirements.txt
├── LICENSE
├── CONTRIBUTING.md
└── README.md
```

The project is separated into different modules based on their responsibilities. The shared data structures and interfaces are defined in interfaces.py, while simulation.py connects the main components and controls the simulation workflow. The api_server.py file provides the backend API that connects the web interface with the simulation system.

## Configuration

The config/ folder contains the main configuration files:

- default_config.yaml — contains the default simulation settings.
- agent_personas.yaml — contains the agent personas and their criteria weights.
- action_bank.yaml — contains the available planning actions and their descriptions.

## Technologies

The project uses the following technologies and libraries:

- Python
- NumPy
- Pandas
- Matplotlib
- PyYAML
- Pytest
- OSMnx 
- FastAPI
- JavaScript
- React
- Vite

## Installation


```bash
git clone <repository-url>
cd city-evolution-simulator
python -m venv venv
```

*Windows:*

```bash
venv\Scripts\activate
```

*macOS/Linux:*

```bash
source venv/bin/activate
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

Navigate to the frontend directory and install the required packages:

```bash
cd src/city_evolution_simulator/user_interaction/frontend
npm install
```

## Running the Simulation

The application consists of a backend API and a frontend interface. Both must be running to use the simulator.

### Start the Backend

From the project root directory, start the API server:

```bash
py -m uvicorn api_server:app --reload --port 8000 
```

The backend API will run on:

```text
http://127.0.0.1:8000
```

### Start the Frontend

Open a new terminal, navigate to the frontend directory, and start the development server:

```bash
cd src/city_evolution_simulator/user_interaction/frontend
npm run dev
```

## License

See the LICENSE file for licensing information.

