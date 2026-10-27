from pathlib import Path
from uuid import uuid4
import shutil

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from city_evolution_simulator.environment import CityEnvironment
from city_evolution_simulator.agents.agent_behavior import (
    DistrictAgentBehavior,
    PERSONALITY_WEIGHTS,
)
from city_evolution_simulator.cultural_evolution import (
    BeliefSpaceCulturalEvolution,
)
from city_evolution_simulator.visualization import CityVisualization
from city_evolution_simulator.scenario.scenario_config import CityScenarioConfig
from city_evolution_simulator.interfaces import AgentSetup
from city_evolution_simulator.simulation import Simulation


ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "data" / "ui_uploads"
OUTPUT_DIR = ROOT / "outputs" / "ui"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="City Evolution Simulator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/outputs",
    StaticFiles(directory=str(ROOT / "outputs")),
    name="outputs",
)


class AgentInput(BaseModel):
    agent_id: int
    agent_type: str
    district_id: int
    neighbor_ids: list[int]
    influence_rate: float
    resistance_rate: float
    user_criteria_weights: dict[str, float]


class ScenarioInput(BaseModel):
    map_source: str
    agents: list[AgentInput]


@app.get("/")
def root():
    return {
        "message": "City Evolution Simulator API is running"
    }


@app.get("/api/agents/personas")
def get_agent_personas():
    return {
        "personas": [
            {
                "agent_type": agent_type,
                "personality_weights": weights,
            }
            for agent_type, weights in PERSONALITY_WEIGHTS.items()
        ]
    }


def build_agent_setups(data: ScenarioInput):
    return [
        AgentSetup(
            agent_id=agent.agent_id,
            agent_type=agent.agent_type,
            district_id=agent.district_id,
            neighbor_ids=agent.neighbor_ids,
            influence_rate=agent.influence_rate,
            resistance_rate=agent.resistance_rate,
            user_criteria_weights=agent.user_criteria_weights,
        )
        for agent in data.agents
    ]


def build_config(data: ScenarioInput):
    builder = CityScenarioConfig()

    config = builder.build_config(
        map_source=data.map_source,
        agent_setups=build_agent_setups(data),
        overrides={
            "config_path": str(
                ROOT / "config" / "default_config.yaml"
            )
        },
    )

    builder.validate(config)

    return config


def district_neighbors(city):
    neighbors = {
        district.district_id: set()
        for district in city.districts
    }

    for row in range(city.rows):
        for col in range(city.cols):
            current = city.cells[row][col].district_id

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
                    and 0 <= nc < city.cols
                ):
                    continue

                other = city.cells[nr][nc].district_id

                if (
                    other is not None
                    and other != current
                ):
                    neighbors[current].add(other)

    return {
        str(district_id): sorted(ids)
        for district_id, ids in neighbors.items()
    }


@app.post("/api/environment/generate")
def generate_environment(
    map_file: UploadFile = File(...)
):
    suffix = Path(
        map_file.filename or ""
    ).suffix.lower()

    if suffix not in {".osm", ".xml"}:
        raise HTTPException(
            status_code=400,
            detail="Please upload an .osm or .xml file.",
        )

    uploaded_path = (
        UPLOAD_DIR / f"{uuid4().hex}{suffix}"
    )

    try:
        with uploaded_path.open("wb") as buffer:
            shutil.copyfileobj(
                map_file.file,
                buffer,
            )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not save map: {error}",
        )

    try:
        builder = CityScenarioConfig()

        config = builder.build_config(
            map_source=str(uploaded_path),
            agent_setups=[],
            overrides={
                "config_path": str(
                    ROOT / "config" / "default_config.yaml"
                )
            },
        )

        environment = CityEnvironment()
        city = environment.generate(config)

        image_name = (
            f"initial_city_{uuid4().hex}.png"
        )

        image_path = (
            OUTPUT_DIR / image_name
        )

        environment.render_city_map(
            city=city,
            title="Initial City Environment",
            output_path=str(image_path),
        )

        return {
            "rows": city.rows,
            "cols": city.cols,
            "num_districts": len(city.districts),
            "district_neighbors": district_neighbors(city),
            "preview_url": (
                f"http://localhost:8000"
                f"/outputs/ui/{image_name}"
            ),
            "map_source": str(uploaded_path),
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.post("/api/scenario/validate")
def validate_scenario(
    data: ScenarioInput
):
    try:
        build_config(data)

        return {
            "valid": True,
            "message": "Scenario configuration is valid.",
        }

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@app.post("/api/simulation/run")
def run_simulation(
    data: ScenarioInput
):
    try:
        config = build_config(data)

        run_id = uuid4().hex

        environment = CityEnvironment()
        agents_module = DistrictAgentBehavior()
        culture = BeliefSpaceCulturalEvolution()

        visualization = CityVisualization(
            output_dir=f"outputs/ui_runs/{run_id}"
        )

        simulation = Simulation(
            environment=environment,
            agents_module=agents_module,
            culture=culture,
            visualization=visualization,
        )

        history, results = simulation.run(
            config
        )

        response = {
            "completed": True,
            "rounds": len(history) - 1,
            "results": results,
        }

        for key in ("initial_map", "final_map"):
            path = results.get(key)

            if path:
                relative = Path(path).as_posix()

                if relative.startswith("outputs/"):
                    response["results"][key] = (
                        "http://localhost:8000/"
                        + relative
                    )

        return response

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
