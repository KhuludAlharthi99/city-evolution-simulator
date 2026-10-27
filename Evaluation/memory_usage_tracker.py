"""
Record detailed memory checkpoints during one city-evolution simulation.
The tracker uses an existing tracemalloc session.
"""

import csv
import tracemalloc
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EVALUATION_DIR = PROJECT_ROOT / "Evaluation"

DEFAULT_CSV_PATH = EVALUATION_DIR / "memory_usage_details.csv"

# ---------------------------------------------------------
# MEMORY TRACKER
# ---------------------------------------------------------

class MemoryUsageTracker:

    def __init__(self, simulation_id, rounds, csv_path=DEFAULT_CSV_PATH):
        """
        Prepare the tracker for one simulation run.
        """

        self.simulation_id = str(simulation_id)

        self.rounds = int(rounds)

        self.csv_path = Path(csv_path)

        self.stage_names = [
            "CREATE MODULES",
            "SCENARIO CONFIG",
            "GENERATING CITY",
            "FIND NEIGHBORS",
            "INITIALIZE AGENTS",
            "SAVE INITIAL STATE",
        ]

        self.stage_names.extend(
            f"ROUND {round_number}"
            for round_number in range(1, self.rounds + 1)
        )

        self.stage_names.extend([
            "VISUALIZATION",
            "PRINT RESULTS",
        ])

        self.current_memory = {}

        self.peak_memory = {}

        self.simulation_peak_bytes = 0

    # -----------------------------------------------------
    # RECORD MEMORY
    # -----------------------------------------------------

    def record(self, stage):
        """
        Record current memory and cumulative peak memory
        at the specified simulation stage.
        """

        if not tracemalloc.is_tracing():
            raise RuntimeError(
                "tracemalloc is not active. "
                "Call start_measurement() before recording memory."
            )

        if stage not in self.stage_names:
            raise ValueError(
                f"Unknown simulation stage: {stage}"
            )

        current_bytes, peak_bytes = tracemalloc.get_traced_memory()

        self.simulation_peak_bytes = max(
            self.simulation_peak_bytes,
            peak_bytes,
        )

        self.current_memory[stage] = (
            current_bytes / (1024 ** 2)
        )

        self.peak_memory[stage] = (
            self.simulation_peak_bytes / (1024 ** 2)
        )

    # -----------------------------------------------------
    # SAVE CSV
    # -----------------------------------------------------

    def save(self, final_peak_memory_bytes=None):
        """
        Save two rows per simulation:
        current memory and peak memory.
        """

        if not self.current_memory:
            raise RuntimeError(
                "No memory checkpoints were recorded."
            )

        if final_peak_memory_bytes is not None:
            final_peak_memory_bytes = int(
                final_peak_memory_bytes
            )

            self.simulation_peak_bytes = max(
                self.simulation_peak_bytes,
                final_peak_memory_bytes,
            )

        last_stage = self.stage_names[-1]

        if last_stage in self.peak_memory:
            self.peak_memory[last_stage] = (
                self.simulation_peak_bytes / (1024 ** 2)
            )

        fieldnames = [
            "SIMULATION ID",
            "MEMORY TYPE",
            *self.stage_names,
        ]

        current_row = {
            "SIMULATION ID": self.simulation_id,
            "MEMORY TYPE": "CURRENT (MIB)",
        }

        peak_row = {
            "SIMULATION ID": self.simulation_id,
            "MEMORY TYPE": "PEAK (MIB)",
        }

        for stage in self.stage_names:
            current_row[stage] = self.current_memory.get(
                stage,
                "",
            )

            peak_row[stage] = self.peak_memory.get(
                stage,
                "",
            )

        self.csv_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        has_existing_content = (
            self.csv_path.exists()
            and self.csv_path.stat().st_size > 0
        )

        with self.csv_path.open(
            "a",
            newline="",
            encoding="utf-8-sig",
        ) as csv_file:

            writer = csv.DictWriter(
                csv_file,
                fieldnames=fieldnames,
            )

            if not has_existing_content:
                writer.writeheader()

            writer.writerow(current_row)
            writer.writerow(peak_row)

        return self.csv_path