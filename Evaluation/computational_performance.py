"""
Performance measurement and evaluation CSV helpers.

This module measures the overall simulation performance and saves
round-by-round evaluation metrics to one CSV file.
"""

import csv
import json
import time
import tracemalloc
from pathlib import Path
from statistics import mean


PROJECT_ROOT = Path(__file__).resolve().parents[1]

EVALUATION_DIR = PROJECT_ROOT / "Evaluation"

CSV_PATH = EVALUATION_DIR / "simulation_evaluation.csv"

REFERENCE_PATH = EVALUATION_DIR / "baseline_reference.json"

#Number of runs to establish the baseline reference
# for normalizing time and memory usage.
BASELINE_RUNS = 10

#weighting factors for time and memory in the computational cost formula.
ALPHA = 0.5
BETA = 0.5


LAND_USE_TYPES = (
    "commercial",
    "green",
    "industrial",
    "mixed_use",
    "no_data",
    "residential",
)


# --------------------------------------------------
# CSV COLUMN NAMES
# --------------------------------------------------

CSV_FIELDS = [
    "simulation_id",
    "rounds",
    "round",
    "diversity",
    "convergence",
    "clustering",
    "commercial",
    "green",
    "industrial",
    "mixed_use",
    "no_data",
    "residential",
    "execution_time_seconds",
    "peak_memory_mib",
    "computational_cost",
]


# --------------------------------------------------
# START AND STOP PERFORMANCE MEASUREMENT
# --------------------------------------------------

def start_measurement():
    """Start measuring execution time and Python-tracked memory."""

    if tracemalloc.is_tracing():
        tracemalloc.stop()

    tracemalloc.start()

    return time.perf_counter()


def stop_measurement(start_time):
    """Return total execution time and peak memory usage."""

    execution_time_seconds = time.perf_counter() - start_time

    _, peak_bytes = tracemalloc.get_traced_memory()

    tracemalloc.stop()

    return {
        "execution_time_seconds": execution_time_seconds,
        "peak_memory_bytes": peak_bytes,
        "peak_memory_mib": peak_bytes / (1024 * 1024),
    }

# --------------------------------------------------
# LOAD AND SAVE THE BASELINE REFERENCE
# --------------------------------------------------

def load_reference():
    """Load the saved baseline reference, if it exists."""

    if not REFERENCE_PATH.exists():
        return None

    with REFERENCE_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_reference(measurements):
    """Calculate and save the average baseline time and memory."""

    reference = {
        "baseline_runs": len(measurements),

        "time_reference_seconds": mean(
            item["execution_time_seconds"]
            for item in measurements
        ),

        "memory_reference_mib": mean(
            item["peak_memory_mib"]
            for item in measurements
        ),

        "alpha": ALPHA,
        "beta": BETA,
    }

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    with REFERENCE_PATH.open("w", encoding="utf-8") as file:
        json.dump(reference, file, indent=4)

    return reference


# --------------------------------------------------
# CALCULATE COMPUTATIONAL COST
# --------------------------------------------------

def calculate_computational_cost(
    execution_time_seconds,
    peak_memory_mib,
    reference,
):
    """Calculate normalized computational cost value"""

    time_reference = reference["time_reference_seconds"]

    memory_reference = reference["memory_reference_mib"]

    if time_reference <= 0 or memory_reference <= 0:
        raise ValueError(
            "Baseline time and memory references must be greater than zero."
        )

    normalized_time = execution_time_seconds / time_reference

    normalized_memory = peak_memory_mib / memory_reference

    computational_cost = (
        reference.get("alpha", ALPHA) * normalized_time
        + reference.get("beta", BETA) * normalized_memory
    )

    return computational_cost


# --------------------------------------------------
# BUILD ONE CSV ROW FOR EACH SIMULATION ROUND
# --------------------------------------------------

def build_evaluation_rows(
    simulation_id,
    rounds,
    round_metrics,
    measurement,
):
    """
    Build one evaluation row per round.

    behavior analysis metrics are saved in every row per round.
    Overall computational performance metrics are saved only in the final-round row.
    """

    rows = []

    for metrics in round_metrics:

        round_number = metrics["round"]

        is_final_round = round_number == rounds

        row = {
            "simulation_id": simulation_id,

            "rounds": rounds,
            
            "round": round_number,

            "diversity": metrics["diversity"],

            "convergence": metrics["convergence"],

            "clustering": metrics["clustering"],

            "execution_time_seconds": "",

            "peak_memory_mib": "",

            "computational_cost": "",
        }

        land_use_distribution = metrics["land_use_distribution"]

        for land_use in LAND_USE_TYPES:

            row[land_use] = land_use_distribution.get(
                land_use,
                0.0,
            )

        if is_final_round:

            row["execution_time_seconds"] = (
                measurement["execution_time_seconds"]
            )

            row["peak_memory_mib"] = (
                measurement["peak_memory_mib"]
            )

        rows.append(row)

    return rows


# --------------------------------------------------
#SAVE EVALUATION ROWS TO THE CSV FILE
# --------------------------------------------------

def save_evaluation_rows(rows):
    """Append evaluation rows to the CSV file."""

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

    write_header = (
        not CSV_PATH.exists()
        or CSV_PATH.stat().st_size == 0
    )

    with CSV_PATH.open(
        "a",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=CSV_FIELDS,
        )

        if write_header:
            writer.writeheader()

        for row in rows:

            writer.writerow({
                field: row.get(field, "")
                for field in CSV_FIELDS
            })