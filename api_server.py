from pathlib import Path
from uuid import uuid4

import json
import shutil

from fastapi import (
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)

from fastapi.middleware.cors import (
    CORSMiddleware,
)

from fastapi.staticfiles import (
    StaticFiles,
)

from pydantic import BaseModel

from city_evolution_simulator.environment import (
    CityEnvironment,
)

from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
    PERSONALITY_WEIGHTS,
)

from city_evolution_simulator.cultural_evolution import (
    BeliefSpaceCulturalEvolution,
)

from city_evolution_simulator.visualization import (
    CityVisualization,
)

from city_evolution_simulator.scenario.scenario_config import (
    CityScenarioConfig,
)

from city_evolution_simulator.interfaces import (
    AgentSetup,
)

from city_evolution_simulator.simulation import (
    Simulation,
)


# =========================================================
# Paths
# =========================================================

ROOT = Path(
    __file__
).resolve().parent


UPLOAD_DIR = (
    ROOT
    / "data"
    / "ui_uploads"
)


OUTPUT_DIR = (
    ROOT
    / "outputs"
    / "ui"
)


UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# =========================================================
# FastAPI
# =========================================================

app = FastAPI(
    title="City Evolution Simulator API"
)


app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
    ],

    allow_credentials=True,

    allow_methods=[
        "*"
    ],

    allow_headers=[
        "*"
    ],
)


app.mount(
    "/outputs",

    StaticFiles(
        directory=str(
            ROOT / "outputs"
        )
    ),

    name="outputs",
)


# =========================================================
# Request models
# =========================================================

class AgentInput(
    BaseModel
):
    agent_id: int

    agent_type: str

    district_id: int

    neighbor_ids: list[int]

    influence_rate: float

    resistance_rate: float

    user_criteria_weights: dict[str, float]


class ScenarioInput(
    BaseModel
):
    map_source: str

    agents: list[
        AgentInput
    ]


# =========================================================
# Root
# =========================================================

@app.get("/")
def root():

    return {
        "message":
            "City Evolution Simulator API is running"
    }


# =========================================================
# Agent personalities
# =========================================================

@app.get(
    "/api/agents/personas"
)
def get_agent_personas():

    return {
        "personas": [
            {
                "agent_type":
                    agent_type,

                "personality_weights":
                    weights,
            }

            for (
                agent_type,
                weights,
            )
            in PERSONALITY_WEIGHTS.items()
        ]
    }


# =========================================================
# Build agent setups
# =========================================================

def build_agent_setups(
    data: ScenarioInput
):

    return [

        AgentSetup(
            agent_id=
                agent.agent_id,

            agent_type=
                agent.agent_type,

            district_id=
                agent.district_id,

            neighbor_ids=
                agent.neighbor_ids,

            influence_rate=
                agent.influence_rate,

            resistance_rate=
                agent.resistance_rate,

            user_criteria_weights=
                agent.user_criteria_weights,
        )

        for agent
        in data.agents
    ]


# =========================================================
# Build scenario config
# =========================================================

def build_config(
    data: ScenarioInput
):

    builder = (
        CityScenarioConfig()
    )


    config = (
        builder.build_config(

            map_source=
                data.map_source,

            agent_setups=
                build_agent_setups(
                    data
                ),

            overrides={
                "config_path":
                    str(
                        ROOT
                        / "config"
                        / "default_config.yaml"
                    )
            },
        )
    )


    builder.validate(
        config
    )


    return config


# =========================================================
# District neighbors
# =========================================================

def district_neighbors(
    city
):

    neighbors = {

        district.district_id:
            set()

        for district
        in city.districts
    }


    for row in range(
        city.rows
    ):

        for col in range(
            city.cols
        ):

            current = (
                city
                .cells[row][col]
                .district_id
            )


            if current is None:
                continue


            for nr, nc in (
                (row - 1, col),
                (row + 1, col),
                (row, col - 1),
                (row, col + 1),
            ):

                if not (
                    0 <= nr < city.rows
                    and
                    0 <= nc < city.cols
                ):
                    continue


                other = (
                    city
                    .cells[nr][nc]
                    .district_id
                )


                if (
                    other is not None
                    and
                    other != current
                ):

                    neighbors[
                        current
                    ].add(
                        other
                    )


    return {

        str(
            district_id
        ):
            sorted(
                ids
            )

        for (
            district_id,
            ids,
        )
        in neighbors.items()
    }


# =========================================================
# Save complete simulation results
# =========================================================

def save_simulation_log(
    history,
    config,
    visualization,
    output_path,
):

    land_use_order = [
        "residential",
        "commercial",
        "industrial",
        "green",
        "mixed_use",
        "no_data",
    ]

    criteria_order = [
        "E",
        "P",
        "A",
        "L",
        "S",
    ]

    # -----------------------------------------------------
    # Save user preferences once
    # -----------------------------------------------------

    user_criteria_weights = {}

    if config.agents:
        user_criteria_weights = dict(
            config.agents[0].user_criteria_weights
            or {}
        )


    # -----------------------------------------------------
    # Save static agent configuration once
    # -----------------------------------------------------

    scenario_agents = []

    for setup in config.agents:

        scenario_agents.append({

            "agent_id":
                setup.agent_id,

            "agent_type":
                setup.agent_type,

            "district_id":
                setup.district_id,

            "neighbor_ids":
                list(
                    setup.neighbor_ids
                ),

            "influence_rate":
                setup.influence_rate,

            "resistance_rate":
                setup.resistance_rate,

            "initial_personality_weights":
                dict(
                    PERSONALITY_WEIGHTS[
                        setup.agent_type
                    ]
                ),
        })


    # -----------------------------------------------------
    # Top-level log structure
    # -----------------------------------------------------

    log_data = {

        "simulation": {

            "total_rounds":
                len(history) - 1,

            "grid_rows":
                config.grid_rows,

            "grid_cols":
                config.grid_cols,

            "num_districts":
                config.num_districts,

            "max_iterations":
                config.max_iterations,

            "alpha":
                config.alpha,

            "random_seed":
                config.random_seed,

            "criteria_order":
                criteria_order,
        },

        "scenario": {

            "map_source":
                str(
                    config.map_source
                ),

            "user_criteria_weights":
                user_criteria_weights,

            "agents":
                scenario_agents,
        },

        "rounds": [],
    }


    # -----------------------------------------------------
    # Every saved round
    # -----------------------------------------------------

    for state in history:

        clustering = (
            visualization
            .compute_clustering_index(
                state.city
            )
        )


        raw_distribution = (
            visualization
            .compute_land_use_distribution(
                state.city
            )
        )


        land_use_distribution = {

            land_use:
                raw_distribution.get(
                    land_use,
                    0.0,
                )

            for land_use
            in land_use_order
        }


        behavior = (
            visualization
            .compute_diversity_convergence(
                state.agents
            )
        )


        round_entry = {

            "round":
                state.step,

            "metrics": {

                "clustering_index":
                    clustering,

                "land_use_distribution":
                    land_use_distribution,

                "agent_diversity":
                    behavior[
                        "diversity"
                    ],

                "agent_convergence":
                    behavior[
                        "convergence"
                    ],
            },

            "agents": [],
        }


        # Round 0 is the initial state before actions
        # and Cultural Evolution.
        if state.step == 0:

            log_data[
                "rounds"
            ].append(
                round_entry
            )

            continue


        # ---------------------------------------------
        # Only save data that changes each round
        # ---------------------------------------------

        for agent in state.agents:

            initial_action = (
                getattr(
                    agent,
                    "initial_action",
                    None,
                )
            )


            final_action = (
                getattr(
                    agent,
                    "final_action",
                    None,
                )
            )


            weights_before = (
                getattr(
                    agent,
                    "weights_before_cultural_evolution",
                    None,
                )
            )


            weights_after = (
                getattr(
                    agent,
                    "weights_after_cultural_evolution",
                    None,
                )
            )


            round_entry[
                "agents"
            ].append({

                "agent_id":
                    agent.agent_id,

                "weights_before":
                    (
                        dict(
                            weights_before
                        )
                        if weights_before
                        is not None
                        else None
                    ),

                "weights_after":
                    (
                        dict(
                            weights_after
                        )
                        if weights_after
                        is not None
                        else None
                    ),

                "initial_action":
                    (
                        initial_action.action_name
                        if initial_action
                        else None
                    ),

                "final_action":
                    (
                        final_action.action_name
                        if final_action
                        else None
                    ),

                "target_cells":
                    (
                        final_action.target_cells
                        if final_action
                        else []
                    ),
            })


        log_data[
            "rounds"
        ].append(
            round_entry
        )


    # -----------------------------------------------------
    # Write JSON
    # -----------------------------------------------------

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            log_data,
            file,
            indent=2,
            ensure_ascii=False,
            default=str,
        )


# =========================================================
# Generate environment
# =========================================================

@app.post(
    "/api/environment/generate"
)
def generate_environment(
    map_file:
        UploadFile =
        File(...)
):

    suffix = (
        Path(
            map_file.filename
            or ""
        )
        .suffix
        .lower()
    )


    if suffix not in {
        ".osm",
        ".xml",
    }:

        raise HTTPException(
            status_code=400,

            detail=(
                "Please upload an "
                ".osm or .xml file."
            ),
        )


    uploaded_path = (
        UPLOAD_DIR
        / (
            f"{uuid4().hex}"
            f"{suffix}"
        )
    )


    try:

        with uploaded_path.open(
            "wb"
        ) as buffer:

            shutil.copyfileobj(
                map_file.file,
                buffer,
            )


    except Exception as error:

        raise HTTPException(
            status_code=500,

            detail=(
                "Could not save map: "
                f"{error}"
            ),
        )


    try:

        builder = (
            CityScenarioConfig()
        )


        config = (
            builder.build_config(

                map_source=
                    str(
                        uploaded_path
                    ),

                agent_setups=[],

                overrides={
                    "config_path":
                        str(
                            ROOT
                            / "config"
                            / "default_config.yaml"
                        )
                },
            )
        )


        environment = (
            CityEnvironment()
        )


        city = (
            environment.generate(
                config
            )
        )


        image_name = (
            "initial_city_"
            f"{uuid4().hex}"
            ".png"
        )


        image_path = (
            OUTPUT_DIR
            / image_name
        )


        environment.render_city_map(

            city=city,

            title=
                "Initial City Environment",

            output_path=
                str(
                    image_path
                ),
        )


        return {

            "rows":
                city.rows,

            "cols":
                city.cols,

            "num_districts":
                len(
                    city.districts
                ),

            "district_neighbors":
                district_neighbors(
                    city
                ),

            "preview_url":
                (
                    "http://localhost:8000"
                    f"/outputs/ui/{image_name}"
                ),

            "map_source":
                str(
                    uploaded_path
                ),
        }


    except Exception as error:

        raise HTTPException(
            status_code=500,

            detail=str(
                error
            ),
        )


# =========================================================
# Validate scenario
# =========================================================

@app.post(
    "/api/scenario/validate"
)
def validate_scenario(
    data: ScenarioInput
):

    try:

        build_config(
            data
        )


        return {

            "valid":
                True,

            "message":
                "Scenario configuration is valid.",
        }


    except Exception as error:

        raise HTTPException(

            status_code=400,

            detail=str(
                error
            ),
        )


# =========================================================
# Run simulation
# =========================================================

@app.post(
    "/api/simulation/run"
)
def run_simulation(
    data: ScenarioInput
):

    try:

        config = (
            build_config(
                data
            )
        )


        run_id = (
            uuid4().hex
        )


        environment = (
            CityEnvironment()
        )


        agents_module = (
            DistrictAgentBehavior()
        )


        culture = (
            BeliefSpaceCulturalEvolution()
        )


        visualization = (
            CityVisualization(

                output_dir=
                    (
                        "outputs/"
                        "ui_runs/"
                        f"{run_id}"
                    )
            )
        )


        simulation = (
            Simulation(

                environment=
                    environment,

                agents_module=
                    agents_module,

                culture=
                    culture,

                visualization=
                    visualization,
            )
        )


        history, results = (
            simulation.run(
                config
            )
        )


        # =================================================
        # Save detailed simulation log
        # =================================================

        simulation_log_path = (

            Path(
                visualization.output_dir
            )

            / "simulation_results.json"
        )


        save_simulation_log(

            history=
                history,

            config=
                config,

            visualization=
                visualization,

            output_path=
                str(
                    simulation_log_path
                ),
        )


        # =================================================
        # Round-by-round frontend data
        # =================================================

        round_states = []


        land_use_order = [
            "residential",
            "commercial",
            "industrial",
            "green",
            "mixed_use",
            "no_data",
        ]


        for state in history:

            round_image_path = (

                Path(
                    visualization.output_dir
                )

                / (
                    "round_"
                    f"{state.step:02d}"
                    ".png"
                )
            )


            environment.render_city_map(

                city=
                    state.city,

                title=
                    (
                        "City State - "
                        f"Round {state.step}"
                    ),

                output_path=
                    str(
                        round_image_path
                    ),
            )


            clustering = (

                visualization
                .compute_clustering_index(
                    state.city
                )
            )


            raw_distribution = (

                visualization
                .compute_land_use_distribution(
                    state.city
                )
            )


            land_use_distribution = {

                land_use:
                    raw_distribution.get(
                        land_use,
                        0.0,
                    )

                for land_use
                in land_use_order
            }


            relative_path = (

                round_image_path
                .as_posix()
            )


            round_states.append({

                "round":
                    state.step,


                "map_url":
                    (
                        "http://localhost:8000/"
                        + relative_path
                    ),


                "clustering":
                    clustering,


                "land_use_distribution":
                    land_use_distribution,
            })
            ##########

        # =================================================
        # Result figures
        # =================================================

        figure_paths = (

            visualization
            .render_test_figures(
                history
            )
        )


        result_figures = {}


        for key in (
            "land_use_figure",
            "clustering_figure",
        ):

            path = (
                figure_paths.get(
                    key
                )
            )


            if path:

                relative = (

                    Path(
                        path
                    )
                    .as_posix()
                )


                if relative.startswith(
                    "outputs/"
                ):

                    result_figures[
                        key
                    ] = (
                        "http://localhost:8000/"
                        + relative
                    )


        # =================================================
        # API response
        # =================================================

        response = {

            "completed":
                True,


            "rounds":
                len(
                    history
                ) - 1,


            "round_states":
                round_states,


            "results":
                results,


            "figures":
                result_figures,
        }


        # =================================================
        # Convert initial/final map paths into URLs
        # =================================================

        for key in (
            "initial_map",
            "final_map",
        ):

            path = (
                results.get(
                    key
                )
            )


            if path:

                relative = (

                    Path(
                        path
                    )
                    .as_posix()
                )


                if relative.startswith(
                    "outputs/"
                ):

                    response[
                        "results"
                    ][key] = (
                        "http://localhost:8000/"
                        + relative
                    )


        return response


    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=str(
                error
            ),
        )