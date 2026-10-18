"""Command-line user interaction for the city simulation (Section 4.2.1).

The workflow follows the map, agent configuration, and results screens
shown in Figures 4.7-4.9. The same interface contract can be used by a
web front end later.
"""

from collections import Counter
from pathlib import Path

import yaml

from city_evolution_simulator.interfaces import (
    AGENT_PERSONAS,
    URBAN_CRITERIA,
    AgentSetup,
    CityState,
    SimulationState,
    UserInteractionBase,
)


class CityUserInteraction(UserInteractionBase):
    """Collect scenario inputs and show simulation progress in a terminal."""

    _LAND_USE_SYMBOLS = {
        "residential": "R",
        "commercial": "C",
        "industrial": "I",
        "green": "G",
        "mixed_use": "M",
    }

    def __init__(self, input_fn=input, output_fn=print, persona_config_path=None):
        self._input = input_fn
        self._output = output_fn
        project_root = Path(__file__).resolve().parents[3]
        self._persona_config_path = (
            Path(persona_config_path)
            if persona_config_path is not None
            else project_root / "config" / "agent_personas.yaml"
        )

    def collect_map_input(self) -> str:
        """Ask for a local OSM extract path before creating the city."""
        default_path = Path("data/test_map.osm")
        while True:
            prompt = "OSM map path"
            if default_path.is_file():
                prompt += f" [{default_path}]"
            source = self._input(f"{prompt}: ").strip().strip('"')
            if not source and default_path.is_file():
                source = str(default_path)
            if not source:
                self._output("Enter the location of an OSM file.")
                continue
            path = Path(source).expanduser()
            if path.suffix.lower() not in (".osm", ".xml"):
                self._output("Select an .osm or .xml file.")
            elif not path.is_file():
                self._output(f"File not found: {path}")
            else:
                return str(path)

    def preview_initial_map(self, city: CityState) -> None:
        """Print the classified grid and a summary of its districts."""
        self._output(f"Initial city: {city.rows} x {city.cols} cells")
        if len(city.cells) == city.rows and all(
            len(row) == city.cols for row in city.cells
        ):
            self._output("Land use: R residential, C commercial, I industrial, "
                         "G green, M mixed use, - unknown")
            for row in city.cells:
                self._output(" ".join(
                    self._LAND_USE_SYMBOLS.get(cell.land_use, "-")
                    for cell in row
                ))
            counts = Counter(cell.land_use or "unknown" for row in city.cells for cell in row)
            self._output("Cell counts: " + ", ".join(
                f"{category}={count}" for category, count in sorted(counts.items())
            ))
        else:
            self._output("The cell grid is not available for preview.")
        for district in sorted(city.districts, key=lambda item: item.district_id):
            self._output(
                f"District {district.district_id}: {len(district.cell_coords)} cells"
            )

    def collect_agent_setup(self, city: CityState) -> list[AgentSetup]:
        """Configure a district agent, rates, and weights for each district."""
        if not city.districts:
            raise ValueError("The city has no districts to configure")

        ids = [district.district_id for district in city.districts]
        if len(ids) != len(set(ids)):
            raise ValueError("District IDs must be unique")
        persona_weights = self._read_personas()
        neighbors = self._district_neighbors(city)
        setups: list[AgentSetup] = []
        for agent_id, district in enumerate(sorted(city.districts, key=lambda d: d.district_id)):
            district_id = district.district_id
            self._output(f"\nDistrict {district_id}")
            persona = self._choose_persona(AGENT_PERSONAS[agent_id % len(AGENT_PERSONAS)])
            influence = self._read_rate("Influence rate", 0.5)
            resistance = self._read_rate("Resistance rate", 0.5)
            weights = self._read_weights(persona_weights[persona])
            setups.append(AgentSetup(
                agent_id=agent_id,
                agent_type=persona,
                district_id=district_id,
                neighbor_ids=sorted(neighbors[district_id]),
                influence_rate=influence,
                resistance_rate=resistance,
                user_criteria_weights=weights,
            ))
        return setups

    def on_round(self, state: SimulationState) -> None:
        """Report the current simulation iteration."""
        self._output(f"Completed simulation round {state.step}")

    def display_results(
        self,
        initial_state: SimulationState,
        final_state: SimulationState,
        summary: dict,
    ) -> None:
        """Show the completed run and any visualization output paths or metrics."""
        self._output("\nSimulation results")
        self._output(f"Rounds completed: {final_state.step - initial_state.step}")
        if not isinstance(summary, dict):
            raise ValueError("Simulation summary must be a dictionary")
        for label, value in summary.items():
            self._output(f"{label.replace('_', ' ').capitalize()}: {value}")

    def _read_personas(self) -> dict[str, dict[str, float]]:
        """Load agent criterion weights from the project's reference data."""
        with self._persona_config_path.open("r", encoding="utf-8") as stream:
            definitions = yaml.safe_load(stream)
        if not isinstance(definitions, dict):
            raise ValueError("Agent persona configuration must be a mapping")
        for name in AGENT_PERSONAS:
            weights = definitions.get(name)
            if not isinstance(weights, dict) or set(weights) != set(URBAN_CRITERIA):
                raise ValueError(f"Missing criteria weights for persona: {name}")
        return definitions

    def _choose_persona(self, default: str) -> str:
        self._output("Agent types: " + ", ".join(
            f"{index + 1}={name}" for index, name in enumerate(AGENT_PERSONAS)
        ))
        while True:
            response = self._input(f"Agent type [{default}]: ").strip()
            if not response:
                return default
            if response.isdigit() and 1 <= int(response) <= len(AGENT_PERSONAS):
                return AGENT_PERSONAS[int(response) - 1]
            if response in AGENT_PERSONAS:
                return response
            self._output("Choose a listed agent type or its number.")

    def _read_rate(self, label: str, default: float) -> float:
        while True:
            response = self._input(f"{label} [{default}]: ").strip()
            try:
                value = default if not response else float(response)
            except ValueError:
                self._output("Enter a number from 0 to 1.")
                continue
            if 0 <= value <= 1:
                return value
            self._output("Enter a number from 0 to 1.")

    def _read_weights(self, defaults: dict[str, float]) -> dict[str, float]:
        formatted = ", ".join(str(defaults[key]) for key in URBAN_CRITERIA)
        while True:
            answer = self._input(
                f"Weights (E,P,A,L,S), total 1 [{formatted}]: "
            ).strip()
            if not answer:
                return {criterion: float(defaults[criterion]) for criterion in URBAN_CRITERIA}
            values = answer.split(",")
            if len(values) != len(URBAN_CRITERIA):
                self._output("Enter five numbers separated by commas.")
                continue
            try:
                weights = [float(item.strip()) for item in values]
            except ValueError:
                self._output("Enter valid numeric weights.")
                continue
            if all(0 <= value <= 1 for value in weights) and abs(sum(weights) - 1) <= 1e-6:
                return dict(zip(URBAN_CRITERIA, weights))
            self._output("Each weight must be from 0 to 1 and the total must equal 1.")

    @staticmethod
    def _district_neighbors(city: CityState) -> dict[int, set[int]]:
        """Find districts sharing at least one horizontal or vertical edge."""
        neighbors = {district.district_id: set() for district in city.districts}
        by_cell = {
            tuple(coord): district.district_id
            for district in city.districts
            for coord in district.cell_coords
        }
        for (row, col), district_id in by_cell.items():
            for adjacent in ((row + 1, col), (row, col + 1)):
                other_id = by_cell.get(adjacent)
                if other_id is not None and other_id != district_id:
                    neighbors[district_id].add(other_id)
                    neighbors[other_id].add(district_id)
        return neighbors
