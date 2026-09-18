"""
City Environment Generation module.
Owner: _assign name_

Builds the 15x15 grid, partitions it into 5 districts, and classifies each
cell's land-use type using the two-stage process from Section 4.2.3:
  Stage 1: OSM land-use tags, where available (largest-area tag wins).
  Stage 2 (fallback): score each land-use category from the spatial
  features in Table 4.1 (see config/action_bank.yaml / report Table 4.1
  for the feature -> category mapping) and assign the highest score, or
  "mixed_use" if no category dominates.

See CityEnvironmentBase in interfaces.py for the exact contract.
"""

from city_evolution_simulator.interfaces import (
    CityEnvironmentBase,
    CityState,
    ScenarioConfig,
)


class CityEnvironment(CityEnvironmentBase):
    def generate(self, config: ScenarioConfig) -> CityState:
        # See CityEnvironmentBase.generate (Section 4.2.3, Table 4.1)
        # Steps to implement:
        #   1. Build a config.grid_rows x config.grid_cols grid of Cell objects.
        #   2. Partition cells into config.num_districts Districts.
        #   3. For each cell, attempt OSM-based classification (Stage 1).
        #   4. For cells without OSM data, run the fallback scoring model (Stage 2).
        raise NotImplementedError

    def apply_cell_changes(self, city: CityState, cell_coords: list[tuple[int, int]], feature_changes: dict[str, float]) -> CityState:
        # See CityEnvironmentBase.apply_cell_changes (Section 4.2.3, 4.2.4.4)
        raise NotImplementedError
