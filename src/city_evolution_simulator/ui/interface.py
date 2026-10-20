"""User Interaction module for City Evolution Simulator."""

from pathlib import Path

from city_evolution_simulator.interfaces import (
    AgentSetup,
    CityState,
    SimulationState,
    UserInteractionBase,
    AGENT_PERSONAS,
    URBAN_CRITERIA,
)


class CityUserInteraction(UserInteractionBase):
    """Command-line interface for configuring and viewing a simulation."""

    def __init__(self):
        self.map_source = None

    def collect_map_input(self) -> str:
        """Ask the user for the path to an OSM map file."""
        while True:
            path = input("Enter the path to your OSM map (.osm or .xml): ").strip()
            path = path.strip('"').strip("'")

            if not path:
                print("A map path is required.")
                continue

            if Path(path).suffix.lower() not in (".osm", ".xml"):
                print("Please provide an .osm or .xml file.")
                continue

            self.map_source = str(Path(path).expanduser())
            print(f"Map selected: {self.map_source}")
            return self.map_source

    def preview_initial_map(self, city: CityState) -> None:
        """Display a text preview of the generated city."""
        print("\n========== INITIAL CITY PREVIEW ==========")
        print(f"Grid size: {city.rows} x {city.cols}")
        print(f"Total cells: {city.rows * city.cols}")
        print(f"Number of districts: {len(city.districts)}")

        for district in city.districts:
            print(
                f"District {district.district_id}: "
                f"{len(district.cell_coords)} cells"
            )

        print("==========================================\n")

    def collect_agent_setup(self, city: CityState) -> list[AgentSetup]:
        """Collect persona, preference weights, and cultural parameters."""
        setups = []
        districts = city.districts

        if not districts:
            raise ValueError("The city has no districts to configure.")

        print("\n========== AGENT CONFIGURATION ==========")
        print("Available agent types:")
        for index, persona in enumerate(AGENT_PERSONAS, start=1):
            print(f"{index}. {persona}")

        for index, district in enumerate(districts):
            print(f"\nConfigure district {district.district_id}")

            while True:
                choice = input(
                    f"Choose agent type (1-{len(AGENT_PERSONAS)}) "
                    f"[default {index % len(AGENT_PERSONAS) + 1}]: "
                ).strip()

                if not choice:
                    agent_type = AGENT_PERSONAS[index % len(AGENT_PERSONAS)]
                    break

                if choice.isdigit() and 1 <= int(choice) <= len(AGENT_PERSONAS):
                    agent_type = AGENT_PERSONAS[int(choice) - 1]
                    break

                print("Invalid choice. Please select a listed number.")

            weights = {}
            print("Enter preference weights between 0 and 1.")
            print("Press Enter to use 0.2 for each criterion.")

            for criterion in URBAN_CRITERIA:
                while True:
                    raw = input(
                        f"Weight for {criterion} [0.2]: "
                    ).strip()

                    if not raw:
                        weights[criterion] = 0.2
                        break

                    try:
                        value = float(raw)
                    except ValueError:
                        print("Enter a valid number.")
                        continue

                    if 0.0 <= value <= 1.0:
                        weights[criterion] = value
                        break

                    print("Weight must be between 0 and 1.")

            influence_rate = self._read_rate(
                "Influence rate [0.5]: ", default=0.5
            )
            resistance_rate = self._read_rate(
                "Resistance rate [0.5]: ", default=0.5
            )

            # Determine adjacent districts by checking shared grid edges.
            district_cells = set(district.cell_coords)
            neighbor_ids = set()

            for row, col in district_cells:
                for nr, nc in (
                    (row - 1, col),
                    (row + 1, col),
                    (row, col - 1),
                    (row, col + 1),
                ):
                    if 0 <= nr < city.rows and 0 <= nc < city.cols:
                        neighbor_id = city.cells[nr][nc].district_id
                        if neighbor_id != district.district_id:
                            neighbor_ids.add(neighbor_id)

            setups.append(
                AgentSetup(
                    agent_id=index,
                    agent_type=agent_type,
                    district_id=district.district_id,
                    neighbor_ids=sorted(neighbor_ids),
                    influence_rate=influence_rate,
                    resistance_rate=resistance_rate,
                    user_criteria_weights=weights,
                )
            )

        print(f"\nConfigured {len(setups)} agents.")
        return setups

    @staticmethod
    def _read_rate(prompt: str, default: float = 0.5) -> float:
        """Read a numeric cultural parameter between zero and one."""
        while True:
            raw = input(prompt).strip()

            if not raw:
                return default

            try:
                value = float(raw)
            except ValueError:
                print("Enter a valid number.")
                continue

            if 0.0 <= value <= 1.0:
                return value

            print("Value must be between 0 and 1.")

    def on_round(self, state: SimulationState) -> None:
        """Report simulation progress."""
        print(f"Simulation round completed: {state.step}")

        if state.metrics:
            print("Metrics:", state.metrics)

    def display_results(
        self,
        initial_state: SimulationState,
        final_state: SimulationState,
        summary: dict,
    ) -> None:
        """Display the final summary and basic before/after information."""
        print("\n========== SIMULATION RESULTS ==========")
        print(f"Initial step: {initial_state.step}")
        print(f"Final step: {final_state.step}")
        print(f"Initial grid: {initial_state.city.rows} x "
              f"{initial_state.city.cols}")
        print(f"Final grid: {final_state.city.rows} x "
              f"{final_state.city.cols}")

        print("\nSummary:")
        if isinstance(summary, dict):
            for key, value in summary.items():
                print(f"- {key}: {value}")
        else:
            print(summary)

        print("========================================\n")
