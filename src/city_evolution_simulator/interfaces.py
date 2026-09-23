"""
Shared contracts for the City Evolution Simulator.

These data structures and abstract base classes are derived directly from
the capstone report (Section 4.2 - System Components). They define WHAT
each module must produce, not HOW - the actual formulas, the action bank
effects, and the cultural evolution mechanics are left for each module's
owner to implement.

Every method below raises NotImplementedError with a pointer to the report
section/table/equation it corresponds to. Replace the body - keep the
signature - so the rest of the pipeline (simulation.py) keeps working.

Changing a signature here is a team decision (see CONTRIBUTING.md).
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Constants from the report
# ---------------------------------------------------------------------------

LAND_USE_TYPES = ["residential", "commercial", "industrial", "green", "mixed_use"]

# Table 4.2 - Agent Preference Weights for Urban Criteria (E, P, A, L, S)
AGENT_PERSONAS = [
    "economic_growth",
    "residential_wellbeing",
    "mobility_oriented",
    "green",
    "industrial_productivity",
]

# Table 4.3 - Action Bank category names (effects are NOT defined here -
# that's the Agent Behavior module's job, see AgentBehaviorBase.apply_action)
ACTION_CATEGORIES = [
    "commercial_features",
    "residential_features",
    "industrial_features",
    "service_features",
    "accessibility_features",
    "environmental_green_features",
]


#Economic Value, Pollution Level, Accessibility, Livability, Service Availability
URBAN_CRITERIA = ["E", "P", "A", "L", "S"]


#spaital features to be extracted from the city map and used in the agent behavior module to calculate urban criteria
SPATIAL_FEATURES = [
    "shops",
    "buildings",
    "schools",
    "hospitals",
    "mosques",
    "parks",
    "roads",
    "intersections",
    "distance_to_main_road",
    "distance_to_city_center",
]

# ---------------------------------------------------------------------------
# Shared data structures
# ---------------------------------------------------------------------------

@dataclass
class AgentSetup:
    """User-configured setup for one district agent before simulation begins (Section 4.2.2, Figure 4.8).

    Produced by the User Interaction / Scenario Configuration modules.
    """
    agent_id: int
    agent_type: str              # one of AGENT_PERSONAS
    district_id: int
    neighbor_ids: list[int]
    influence_rate: float        # 0..1 - Section 4.2.5
    resistance_rate: float       # 0..1 - Section 4.2.5
    user_criteria_weights: dict #  user override of
    # {"E":.., "P":.., "A":.., "L":.., "S":..} used in Wfinal = a*Wagent + (1-a)*Wuser



@dataclass
class ScenarioConfig:
    """Parameters that fully describe one simulation run (Section 4.2.2).

    TODO (Scenario Configuration module owner): decide the exact set of
    fields you need to represent the three input categories described in
    Section 4.2.2:
      1) Map input (city map / OSM source)
      2) Agent behavior inputs (agent-to-district assignment, criteria
         preferences)
      3) Cultural evolution inputs (influence_rate, resistance_rate per
         agent)
    The fields below are a starting point taken from the report - add /
    adjust as needed, and update ScenarioConfigBase.validate() accordingly.
    """
    map_source: str              # path to city map / OSM extract
    agents: list[AgentSetup] = field(default_factory=list)  # list[AgentSetup], one per district

    grid_rows: int = 15               # Section 4.2: 15x15 grid, 225 cells
    grid_cols: int = 15
    num_districts: int = 5            # Section 4.2: 5 districts, 1 agent each
    max_iterations: int = 30          # Section 4.2.4.4: "after 30 iteration"
    alpha: float = 0.5                # Wfinal = alpha*Wagent + (1-alpha)*Wuser
    random_seed: int = 42
   
   



@dataclass
class Cell:
    """One grid cell (Section 4.2.3)."""
    row: int
    col: int
    district_id: int
    land_use: Optional[str] = None    # one of LAND_USE_TYPES, or None until classified
    # Raw spatial features used for classification - Table 4.1. Populate the
    # keys your fallback classifier (or OSM extraction) actually uses, e.g.:
    # "num_shops", "dist_to_main_road", "num_buildings", "num_schools",
    # "num_mosques", "num_clinics", "dist_to_center", "num_parks"
    features: dict[str, float] = field(default_factory=dict)



@dataclass
class District:
    """A group of cells managed by one agent (Section 4.2.4.1).

    `criteria` should hold the criteria vector Xi = [E, P, A, L, S] once
    computed by the Agent Behavior module.
    """
    district_id: int
    cell_coords: list = field(default_factory=list)   # list[(row, col)]
    criteria: dict[str, float] = field(default_factory=dict)          # {"E":.., "P":.., "A":.., "L":.., "S":..}


 
@dataclass
class ActionChoice:
    action_name: str
    target_cells: list[tuple[int, int]]
    feature_changes: dict[str, float]


@dataclass
class DistrictAgent:
    """One of the five district-managing agents-actual agent during the simulation (Section 4.2.4.2, Table 4.2).

    `personality_weights` = the fixed base weights for this agent's persona
    (Table 4.2).
     `belief_weights` = the agent's current (possibly
    culturally-influenced) weights - this is the agent's "belief space"
    from Section 4.2.5 / Figure 4.3. They start out equal to
    personality_weights and may drift due to cultural evolution.
    """
    agent_id: int
    agent_type: str
    district_id: int

    personality_weights: dict[str, float]
    belief_weights: dict[str, float]
    user_criteria_weights: dict[str, float]

    influence_rate: float
    resistance_rate: float
    neighbor_ids: list[int]

    initial_action: Optional[ActionChoice] = None
    final_action: Optional[ActionChoice] = None

@dataclass
class CityState:
    """The full city grid + district partitioning at a point in time."""
    rows: int
    cols: int
    cells: list[list[Cell]]                      # 2D list[Cell], cells[row][col]
    districts: list[District]   # list[District]
   


@dataclass
class SimulationState:
    """Full snapshot passed between modules each tick / round."""
    city: CityState
    agents: list[DistrictAgent]                     # list[DistrictAgent]
    step: int                                       # iteration step of simulation

    metrics: dict[str, float] = field(default_factory=dict)    



# ---------------------------------------------------------------------------
# Component 1 - User Interaction  (Section 4.2.1)
# ---------------------------------------------------------------------------

class UserInteractionBase(ABC):
    """Collects map + scenario input from the user and reports results back.

    The report's prototypes (Figures 4.7-4.9) describe a 3-step flow:
    Upload Map -> Agent Configuration -> Results.
    """

    @abstractmethod
    def collect_map_input(self) -> str:
        """Return the path/handle to the city map the user uploaded
        (Figure 4.7). This is what ScenarioConfig.map_source should be set
        to."""
        raise NotImplementedError("TODO: implement map upload/selection (Section 4.2.1, Figure 4.7)")


    @abstractmethod
    def preview_initial_map( self, city: CityState ) -> None:
        """Display the processed initial city with district boundaries and classified cells before agent configuration."""
        raise NotImplementedError


    @abstractmethod
    def collect_agent_setup( self, city: CityState, ) -> list[AgentSetup]:
        """Collect the user's agent assignment, urban preferences, influence rate, and resistance rate for each district."""
        raise NotImplementedError

    @abstractmethod
    def on_round(self, state: SimulationState) -> None:
        """Called once per simulation round; show progress."""
        raise NotImplementedError("TODO: implement progress reporting")

    @abstractmethod
    def display_results(self, initial_state: SimulationState, final_state: SimulationState,
                         summary: dict) -> None:
        """Display before/after maps and metrics (Figure 4.9, Section 4.2.6)."""
        raise NotImplementedError("TODO: implement results screen (Section 4.2.6, Figure 4.9)")


# ---------------------------------------------------------------------------
# Component 2 - Scenario Configuration  (Section 4.2.2)
# ---------------------------------------------------------------------------

class ScenarioConfigBase(ABC):
    """Turns raw user input (map + agent setup) into a validated ScenarioConfig."""
    """Builds and validates the configuration for one simulation run."""

    @abstractmethod
    def build_config( self,map_source: str,agent_setups: list[AgentSetup],overrides: dict ) -> ScenarioConfig:

        """Combine the map source, list[AgentSetup], and any extra overrides
        (e.g. from a config file or CLI flags) into one ScenarioConfig."""

        """Build a ScenarioConfig from the map source, agent setups,
        and optional overrides.

        agent_setups may be empty when the configuration is first used
        to generate and preview the initial city.
        """
        raise NotImplementedError("TODO: implement config assembly (Section 4.2.2)")

    @abstractmethod
    def validate(self, config: ScenarioConfig) -> None:
        """Validate the completed configuration before simulation starts."""
        """Raise ValueError if config is invalid. At minimum, check:
        - exactly num_districts agents are assigned, one per district
        - influence_rate / resistance_rate are within [0, 1]
        - alpha is within [0, 1]
        - grid_rows * grid_cols is evenly divisible by num_districts
          (Section 4.2: 15x15 grid / 5 districts = 45 cells each)
        """
        raise NotImplementedError("TODO: implement validation (Section 4.2.2)")


# ---------------------------------------------------------------------------
# Component 3 - City Environment Generation  (Section 4.2.3)
# ---------------------------------------------------------------------------

class CityEnvironmentBase(ABC):
    """Builds and evolves the grid-based city environment."""

    @abstractmethod
    def generate(self, config: ScenarioConfig) -> CityState:
        """Build the initial CityState:
        1. Create a grid_rows x grid_cols grid of Cells and partition it
           into config.num_districts contiguous Districts (report uses 5
           districts of 3 consecutive rows each for the 15x15 case, but
           don't hardcode this if you support other grid sizes).
        2. Classify every cell's land_use using the two-stage process from
           Section 4.2.3:
             a) Stage 1 - if OSM land-use data is available for
                config.map_source, use the OSM tag occupying the largest
                area within the cell.
             b) Stage 2 (fallback) - for cells without OSM data, score each
                land-use category using the spatial features in Table 4.1
                (num_shops, dist_to_main_road, num_buildings, num_schools,
                num_mosques, num_clinics, dist_to_center, num_parks) and
                assign the highest-scoring category, or "mixed_use" if no
                category clearly dominates.
        """
        raise NotImplementedError("TODO: implement grid + land-use generation (Section 4.2.3, Table 4.1)")

    @abstractmethod
    def apply_cell_changes(self, city: CityState, cell_coords: list[tuple[int, int]], feature_changes: dict[str, float]) -> CityState:
        """Apply a set of feature changes to the given cells (e.g. add a
        shop, remove a school) and re-run the classification process so
        cell.land_use reflects the new features. Called by the Agent
        Behavior module when it executes an action from the action bank
        (Table 4.3)."""
        raise NotImplementedError("TODO: implement cell feature updates + reclassification (Section 4.2.3, 4.2.4.4)")


# ---------------------------------------------------------------------------
# Component 4 - Agent Behavior Processing  (Section 4.2.4)
# ---------------------------------------------------------------------------

class AgentBehaviorBase(ABC):
    """Creates the five district agents and drives their planning decisions."""

    @abstractmethod
    def initialize_agents(self, config: ScenarioConfig, city: CityState) -> list[DistrictAgent]:
        """Create one DistrictAgent per entry in config.agents. Set
        personality_weights from Table 4.2 based on agent_type, and
        initialize belief_weights = personality_weights (no cultural
        influence has happened yet).

        Initialize each agent using:
        - its agent type and assigned district
        - predefined personality weights
        - user preference weights
        - influence and resistance rates
        - neighboring agents
        """
        raise NotImplementedError("TODO: implement agent creation from Table 4.2 personas (Section 4.2.4.2)")

    @abstractmethod
    def compute_urban_criteria(self, district: District, city: CityState) -> dict[str, float]:
        """Compute the criteria vector Xi = [E, P, A, L, S] for this
        district by averaging per-cell feature indicators across all cells
        in the district (Section 4.2.4.1). Implement the five sub-formulas:
          a. Economic Value:   Ei = CommercialRatio + ShopDensity + MainRoadAccessibility
          b. Accessibility:    Ai = RoadDensity + IntersectionDensity + 1/(1+dist_center)
          c. Pollution Level:  Pi = MainRoadExposure + IndustrialExposure - GreenCoverage
          d. Service Avail.:   Si = SchoolAccess + HealthcareAccess + WorshipPlaceAccess
                                     + CommercialAccess + ParkAccess
          e. Livability:       Li = GreenCoverage + ResidentialRatio + ServiceAvailability - PollutionLevel
        Return {"E":.., "P":.., "A":.., "L":.., "S":..} and also store it on
        district.state.

        Store the resulting values in district.criteria and return them.
        """
        raise NotImplementedError("TODO: implement criteria formulas a-e (Section 4.2.4.1)")

    @abstractmethod
    def compute_local_performance(self, agent: DistrictAgent, criteria: dict[str, float], config: ScenarioConfig) -> float:
        """Compute Performance_i using the agent's blended weights:
          Wfinal = alpha * Wagent + (1 - alpha) * Wuser
          Performance_i = wE*E - wP*P + wA*A + wL*L + wS*S
        Use agent.belief_weights (not personality_weights) as Wagent, since
        belief_weights may have been shifted by cultural evolution.

        """
        raise NotImplementedError("TODO: implement weighted performance formula (Section 4.2.4.3)")

    @abstractmethod
    def get_feasible_actions(self, district: District, city: CityState) -> list[ActionChoice]:
        """Generate all currently feasible action-location combinations
        for the district.

        Each ActionChoice contains:
        - the action name
        - the target cell(s)
        - feature_changes: dict[str, float]

        Only locations satisfying the action's spatial requirements
        should be returned.
        """
        raise NotImplementedError("TODO: implement feasibility check against Table 4.3 (Section 4.2.4.4)")

    @abstractmethod
    def select_action(self,agent: DistrictAgent,district: District,city: CityState,feasible_actions: list[ActionChoice],
    current_performance: float,config: ScenarioConfig,environment: CityEnvironmentBase,) -> Optional[ActionChoice]:
        
        """Evaluate each feasible action-location combination on a temporary copy
        of the city using CityEnvironment for cell updates and reclassification.
        Return the action that gives the highest Local Performance improvement,
        or None if no action improves the current performance.

        This method is run again after cultural evolution if the agent's
        personality weights change.
        """
        raise NotImplementedError("TODO: implement action selection ")

# ---------------------------------------------------------------------------
# Component 5 - Cultural Evolution  (Section 4.2.5, Algorithm 1)
# ---------------------------------------------------------------------------

class CulturalEvolutionBase(ABC):
    """
    Implements the belief-space influence/resistance mechanism.

    Cultural evolution occurs in two stages:

    1. Social influence updates agents' belief_weights.
    2. After all interactions finish, resistance updates
       personality_weights toward the final belief space.
    """

    @abstractmethod
    def get_neighbors(self, agent: DistrictAgent,agents: list[DistrictAgent],) -> list[DistrictAgent]:
        """
        Return the DistrictAgents managing districts adjacent
        to the given agent's district.

        Neighbor relationships are stored in agent.neighbor_ids.
        """
        raise NotImplementedError


    @abstractmethod
    def apply_influence( self, agent: DistrictAgent, neighbors: list[DistrictAgent],) -> dict[str, float]:
        """
        Apply cultural influence from the given neighboring agent(s)
        to agent's belief_weights.

        Influence is probabilistic and may occur in both the main
        and reverse directions.

        Return the resulting belief_weights.
        """
        raise NotImplementedError


    @abstractmethod
    def apply_resistance(self,agent: DistrictAgent,new_belief_weights: dict[str, float],) -> bool:
        """
        Update agent.personality_weights toward its final belief space
        according to the agent's resistance_rate.

        Resistance is applied once after all social interactions in
        the round are finished.

        Return True if personality_weights changed.
        """
        raise NotImplementedError


    @abstractmethod
    def step(self,agents: list[DistrictAgent],) -> list[int]:
        """
        Run one complete cultural-evolution round.

        During the social-interaction stage:
        - each agent gets one opportunity to initiate an interaction
        - it randomly selects one available neighboring agent
        - the same pair cannot interact twice in the same round
        - an agent may participate in multiple interactions with
          different neighbors
        - main and reverse influence are both possible
        - belief_weights are updated sequentially

        After all interactions:
        - resistance is applied once to each affected agent
        - personality_weights may change

        Return the IDs of agents whose personality_weights changed.
        """
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Component 6 - Result Visualization  (Section 4.2.6, 5.3.1)
# ---------------------------------------------------------------------------

class VisualizationBase(ABC):
    """Renders the city grid and computes the map-level / agent-level metrics."""

    @abstractmethod
    def render_map(self, city: CityState, title: str) -> Any:
        """Render one city grid as a color-coded land-use map (Table 5.1
        color scheme: residential=yellow, commercial=blue, industrial=grey,
        green=green, mixed=red). Used for both the "before" and "after"
        maps (Figures 5.1 / 5.2, 4.9)."""
        raise NotImplementedError("TODO: implement land-use map rendering (Section 4.2.6, Table 5.1)")

    @abstractmethod
    def compute_clustering_index(self, city: CityState) -> float:
        """Spatial Clustering Index (Section 5.3.1):
            CI = (# same-type neighboring cell pairs) / (total # neighboring cell pairs)
        Returns a value in [0, 1]."""
        raise NotImplementedError("TODO: implement clustering index formula (Section 5.3.1)")

    @abstractmethod
    def compute_land_use_distribution(self, city: CityState) -> dict:
        """Land-Use Distribution (Table 5.4):
            LU_k = (# cells of type k) / (total # cells) * 100
        Return {"residential": .., "commercial": .., "industrial": ..,
        "green": .., "mixed_use": ..} as percentages."""
        raise NotImplementedError("TODO: implement land-use percentage formula (Section 5.3.1, eq. 5.1)")

    @abstractmethod
    def compute_diversity_convergence(self, agents: list) -> dict:
        """Agent-level behavioral metrics (Section 5.3.1):
          - pairwise Euclidean distance between agents' belief_weights
            vectors (E,P,A,L,S)
          - Diversity = average pairwise distance across all agent pairs
          - Convergence = 1 / (1 + Diversity)
        Return {"diversity": .., "convergence": ..}."""
        raise NotImplementedError("TODO: implement Euclidean distance / diversity / convergence formulas (Section 5.3.1)")

    @abstractmethod
    def render_summary(self, history: list) -> Any:
        """Called at the end with the full list[SimulationState] history.
        Produce the before/after maps plus all metrics above, save/export
        them, and return whatever handle (paths, figure objects) the UI
        module needs to display results (Figure 4.9)."""
        raise NotImplementedError("TODO: implement full results summary (Section 4.2.6, 5.2, 5.3.1)")
