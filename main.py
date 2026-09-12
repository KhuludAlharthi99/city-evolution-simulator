#!/usr/bin/env python
"""
Entry point for the City Evolution Simulator.

Usage:
    python main.py --config config/default_config.yaml

This will not run successfully until each module's stub methods
(interfaces.py) are implemented - that's expected. Use it to sanity-check
your own module in isolation first (import just your class and test it
directly, see tests/), then run the full pipeline once most modules are
in place.
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from city_evolution_simulator.simulation import Simulation
from city_evolution_simulator.ui import CityUserInteraction
from city_evolution_simulator.scenario import CityScenarioConfig
from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents import DistrictAgentBehavior
from city_evolution_simulator.cultural_evolution import BeliefSpaceCulturalEvolution
from city_evolution_simulator.visualization import CityVisualization


def parse_args():
    parser = argparse.ArgumentParser(description="Run the City Evolution Simulator.")
    parser.add_argument("--config", default="config/default_config.yaml",
                         help="Path to scenario YAML config (reference values only "
                              "until scenario_config.py reads it).")
    parser.add_argument("--iterations", type=int, default=None, help="Override max_iterations.")
    parser.add_argument("--seed", type=int, default=None, help="Override random_seed.")
    return parser.parse_args()


def main():
    args = parse_args()

    overrides = {
        "max_iterations": args.iterations,
        "random_seed": args.seed,
        "config_path": args.config,
    }

    sim = Simulation(
        ui=CityUserInteraction(),
        scenario=CityScenarioConfig(),
        environment=CityEnvironment(),
        agents_module=DistrictAgentBehavior(),
        culture=BeliefSpaceCulturalEvolution(),
        visualization=CityVisualization(output_dir="outputs"),
        config_overrides=overrides,
    )

    sim.run()


if __name__ == "__main__":
    main()
