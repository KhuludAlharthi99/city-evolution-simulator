import { useMemo, useRef, useState } from "react";
import "./App.css";
import {
  generateEnvironment,
  getPersonas,
  validateScenario,
} from "./api";

const CRITERIA = [
  ["E", "Economic Value"],
  ["P", "Pollution Level"],
  ["A", "Accessibility"],
  ["L", "Livability"],
  ["S", "Service Availability"],
];

const DEFAULT_USER_WEIGHTS = {
  E: 0.20,
  P: 0.20,
  A: 0.20,
  L: 0.20,
  S: 0.20,
};

function formatPersona(value) {
  return value
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

function Sidebar({ screen }) {
  return (
    <aside className="sidebar">
      <div>
        <h1>
          CITY
          <br />
          EVOLUTION
          <br />
          SIMULATOR
        </h1>

        <p className="tagline">
          A Multi-Agent Cultural Evolution Simulator for Urban Planning Scenarios
        </p>

        <nav>
          <button className={screen === 1 ? "active" : ""}>Environment</button>
          <button className={screen === 2 ? "active" : ""}>Agents</button>
          <button disabled>Results</button>
        </nav>
      </div>

      
    </aside>
  );
}

function Header({ screen }) {
  return (
    <header className="topbar">
      <div>
        <h2>{screen === 1 ? "Environment Setup" : "Agent Configuration"}</h2>
        <p>
          {screen === 1
            ? "Upload the city map and generate the initial simulation environment."
            : "Assign agents to districts, choose your urban preferences and cultural rates."}
        </p>
      </div>

      <div className="steps">
        <span className={screen >= 1 ? "current" : ""}>
          1<small>Environment</small>
        </span>
        <span className={screen >= 2 ? "current" : ""}>
          2<small>Agents</small>
        </span>
        <span>
          3<small>Results</small>
        </span>
      </div>
    </header>
  );
}

export default function App() {
  const inputRef = useRef(null);

  const [screen, setScreen] = useState(1);

  const [file, setFile] = useState(null);
  const [mapName, setMapName] = useState("");
  const [environment, setEnvironment] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");

  const [personas, setPersonas] = useState([]);
  const [agents, setAgents] = useState([]);
  const [selectedAgentId, setSelectedAgentId] = useState(0);
  const [userCriteriaWeights, setUserCriteriaWeights] = useState({ ...DEFAULT_USER_WEIGHTS });
  const [scenarioStatus, setScenarioStatus] = useState("");
  const [scenarioError, setScenarioError] = useState("");

  async function useFile(selected) {
    if (!selected) return;

    const lower = selected.name.toLowerCase();

    if (!lower.endsWith(".osm") && !lower.endsWith(".xml")) {
      setError("Please upload an .osm or .xml file.");
      return;
    }

    setError("");
    setFile(selected);

    if (!mapName) {
      setMapName(selected.name.replace(/\.(osm|xml)$/i, ""));
    }

    setStatus("loading");

    try {
      const result = await generateEnvironment(selected);
      setEnvironment(result);
      setStatus("success");
    } catch (e) {
      setEnvironment(null);
      setStatus("error");
      setError(e.message || "Could not generate the environment.");
    }
  }

  async function openAgentsScreen() {
    try {
      const result = await getPersonas();

      setPersonas(result.personas);

      setAgents(
        result.personas.map((persona, index) => ({
          agent_id: index,
          agent_type: persona.agent_type,
          district_id: index,
          influence_rate: 0.5,
          resistance_rate: 0.5,
        }))
      );

      setSelectedAgentId(0);
      setUserCriteriaWeights({ ...DEFAULT_USER_WEIGHTS });
      setScreen(2);
    } catch (e) {
      setError(e.message || "Could not load agent personalities.");
    }
  }

  function updateAgent(agentId, updates) {
    setAgents((current) =>
      current.map((agent) =>
        agent.agent_id === agentId
          ? { ...agent, ...updates }
          : agent
      )
    );

    setScenarioStatus("");
    setScenarioError("");
  }

  function changeAgentDistrict(agentId, newDistrictId) {
    setAgents((current) => {
      const selectedAgent = current.find(
        (agent) => agent.agent_id === agentId
      );

      const otherAgent = current.find(
        (agent) =>
          agent.agent_id !== agentId &&
          agent.district_id === newDistrictId
      );

      return current.map((agent) => {
        if (agent.agent_id === agentId) {
          return {
            ...agent,
            district_id: newDistrictId,
          };
        }

        if (otherAgent && agent.agent_id === otherAgent.agent_id) {
          return {
            ...agent,
            district_id: selectedAgent.district_id,
          };
        }

        return agent;
      });
    });

    setScenarioStatus("");
    setScenarioError("");
  }

  function updateUserWeight(criterion, rawValue) {
    const otherWeightsTotal = Object.entries(userCriteriaWeights)
      .filter(([key]) => key !== criterion)
      .reduce((sum, [, value]) => sum + Number(value), 0);

    const maxAllowed = Math.max(0, 1 - otherWeightsTotal);
    const requestedValue = Number(rawValue);
    const value = Math.max(0, Math.min(maxAllowed, requestedValue));

    setUserCriteriaWeights((current) => ({
      ...current,
      [criterion]: value,
    }));

    setScenarioStatus("");
    setScenarioError("");
  }

  function districtUsedByOtherAgent(districtId, currentAgentId) {
    return agents.some(
      (agent) =>
        agent.agent_id !== currentAgentId &&
        agent.district_id === districtId
    );
  }

  const selectedAgent =
    agents.find((agent) => agent.agent_id === selectedAgentId) || null;

  const userWeightSum = useMemo(() => {
    return Object.values(userCriteriaWeights).reduce(
      (sum, value) => sum + Number(value),
      0
    );
  }, [userCriteriaWeights]);

  function allWeightSumsValid() {
    return Math.abs(userWeightSum - 1) < 0.000001;
  }

  function buildAgentPayload() {
    const districtToAgent = {};

    for (const agent of agents) {
      districtToAgent[agent.district_id] = agent.agent_id;
    }

    return agents.map((agent) => {
      const neighboringDistricts =
        environment.district_neighbors?.[String(agent.district_id)] || [];

      const neighborIds = neighboringDistricts
        .map((districtId) => districtToAgent[districtId])
        .filter((agentId) => agentId !== undefined && agentId !== null);

      return {
        ...agent,
        user_criteria_weights: { ...userCriteriaWeights },
        neighbor_ids: [...new Set(neighborIds)].sort((a, b) => a - b),
      };
    });
  }

  async function handleValidateScenario() {
    setScenarioError("");
    setScenarioStatus("validating");

    try {
      const result = await validateScenario({
        map_source: environment.map_source,
        agents: buildAgentPayload(),
      });

      if (result.valid) {
        setScenarioStatus("valid");
      }
    } catch (e) {
      setScenarioStatus("error");
      setScenarioError(e.message || "Scenario validation failed.");
    }
  }

  if (screen === 2) {
    return (
      <div className="shell">
        <Sidebar screen={2} />

        <main>
          <Header screen={2} />

          <div className="agent-layout">
            <section className="card district-map-card">
              <h3>District Map</h3>
              <p className="section-help">
                Use the map to see where each district is located before assigning agents.
              </p>
              <div className="agent-map-preview">
                {environment?.preview_url && (
                  <img src={environment.preview_url} alt="District map preview" />
                )}
              </div>
            </section>

            <section className="card agents-card">
              <h3>Agent Configuration</h3>
              <p className="section-help">
                Assign each predefined agent to one district and set its influence and resistance rates.
              </p>
              <div className="agent-list">
                {agents.map((agent) => (
                  <div
                    key={agent.agent_id}
                    className={`agent-row ${
                      selectedAgentId === agent.agent_id ? "selected" : ""
                    }`}
                    onClick={() => setSelectedAgentId(agent.agent_id)}
                  >
                    <div className="agent-name">
                      <strong>{formatPersona(agent.agent_type)}</strong>
                      <small>Agent {agent.agent_id}</small>
                    </div>
                    <label>
                      Resistance
                      <div className="rate-control">
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.01"
                          value={agent.resistance_rate}
                          onClick={(e) => e.stopPropagation()}
                          onChange={(e) =>
                            updateAgent(agent.agent_id, {
                              resistance_rate: Number(e.target.value),
                            })
                          }
                        />
                        <span>{agent.resistance_rate.toFixed(2)}</span>
                      </div>
                    </label>
                    <label>
                      Influence
                      <div className="rate-control">
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.01"
                          value={agent.influence_rate}
                          onClick={(e) => e.stopPropagation()}
                          onChange={(e) =>
                            updateAgent(agent.agent_id, {
                              influence_rate: Number(e.target.value),
                            })
                          }
                        />
                        <span>{agent.influence_rate.toFixed(2)}</span>
                      </div>
                    </label>
                    <label>
                      District
                      <select
                        value={agent.district_id}
                        onChange={(e) =>
                          changeAgentDistrict(
                            agent.agent_id,
                            Number(e.target.value)
                          )
                        }
                      >
                        {Array.from(
                          { length: environment.num_districts },
                          (_, districtId) => (
                            <option
                              key={districtId}
                              value={districtId}
                            >
                              District {districtId}
                            </option>
                          )
                        )}
                      </select>
                    </label>
                  </div>
                ))}
              </div>
            </section>

            <section className="card priorities-card">
              <h3>Set Your Urban Criteria Preferences</h3>
              <p className="section-help">
                Distribute a total weight of 1.00 across the five criteria. Each control automatically respects the remaining available weight.
              </p>

              <div className="criteria-list">
                {CRITERIA.map(([criterion, label]) => (
                  <label className="criterion-row" key={criterion}>
                    <span>{label}</span>

                    <input
                      type="range"
                      min="0"
                      max={Math.max(
                        0,
                        1 -
                          Object.entries(userCriteriaWeights)
                            .filter(([key]) => key !== criterion)
                            .reduce(
                              (sum, [, value]) => sum + Number(value),
                              0
                            )
                      )}
                      step="0.01"
                      value={userCriteriaWeights[criterion]}
                      onChange={(e) =>
                        updateUserWeight(criterion, e.target.value)
                      }
                    />

                    <input
                      className="number-input"
                      type="number"
                      min="0"
                      max={Math.max(
                        0,
                        1 -
                          Object.entries(userCriteriaWeights)
                            .filter(([key]) => key !== criterion)
                            .reduce(
                              (sum, [, value]) => sum + Number(value),
                              0
                            )
                      )}
                      step="0.01"
                      value={userCriteriaWeights[criterion]}
                      onChange={(e) =>
                        updateUserWeight(criterion, e.target.value)
                      }
                    />
                  </label>
                ))}
              </div>

              <div
                className={`sum-box ${
                  Math.abs(userWeightSum - 1) < 0.000001
                    ? "valid"
                    : "invalid"
                }`}
              >
                {Math.abs(userWeightSum - 1) < 0.000001
                  ? "Total allocated: 1.00 ✓"
                  : `Remaining weight: ${Math.max(
                      0,
                      1 - userWeightSum
                    ).toFixed(2)}`}
              </div>
            </section>
          </div>

          {scenarioError && (
            <p className="scenario-message error">{scenarioError}</p>
          )}

          {scenarioStatus === "valid" && (
            <p className="scenario-message success">
              Scenario configuration is valid.
            </p>
          )}

          <footer>
            <button className="secondary" onClick={() => setScreen(1)}>
              ← Back
            </button>

            <button
              className="primary"
              disabled={!allWeightSumsValid() || scenarioStatus === "validating"}
              onClick={handleValidateScenario}
            >
              {scenarioStatus === "validating"
                ? "Validating..."
                : "Validate & Continue →"}
            </button>
          </footer>
        </main>
      </div>
    );
  }

  return (
    <div className="shell">
      <Sidebar screen={1} />

      <main>
        <Header screen={1} />

        <div className="layout">
          <div className="left">
            <section className="card">
              <h3>Upload Your Map</h3>

              <div
                className="drop"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  useFile(e.dataTransfer.files?.[0]);
                }}
              >
                <div className="uploadIcon">⇩</div>
                <strong>Drag or drop map file here</strong>
                <span>or</span>

                <button
                  className="primary"
                  onClick={() => inputRef.current?.click()}
                >
                  Browse File
                </button>

                <input
                  ref={inputRef}
                  hidden
                  type="file"
                  accept=".osm,.xml"
                  onChange={(e) => useFile(e.target.files?.[0])}
                />

                <small>{file ? file.name : "No map selected"}</small>
              </div>

              {error && <p className="error">{error}</p>}
            </section>

            <section className="card">
              <h3>Map Information</h3>

              <label>
                Map Name
                <input
                  value={mapName}
                  onChange={(e) => setMapName(e.target.value)}
                  placeholder="Enter map name"
                />
              </label>

              <div className="row">
                <span>Status</span>
                <b>{status}</b>
              </div>

              {environment && (
                <>
                  <div className="row">
                    <span>Grid Size</span>
                    <b>
                      {environment.rows} × {environment.cols}
                    </b>
                  </div>

                  <div className="row">
                    <span>Districts</span>
                    <b>{environment.num_districts}</b>
                  </div>
                </>
              )}
            </section>
          </div>

          <section className="card previewCard">
            <div className="titleRow">
              <h3>Environment Generated</h3>
              {environment && <span className="badge">Ready</span>}
            </div>

            <div className="preview">
              {status === "loading" && (
                <div className="center">
                  <div className="spinner" />
                  <b>Generating environment...</b>
                </div>
              )}

              {status !== "loading" && !environment && (
                <div className="center">
                  <b>No environment generated yet</b>
                  <p>Upload an OSM/XML file to preview the city.</p>
                </div>
              )}

              {environment?.preview_url && (
                <img
                  src={environment.preview_url}
                  alt="Generated city environment"
                />
              )}
            </div>
          </section>

          <aside className="card legend">
            <h3>Land Use Categories</h3>

            {[
              ["residential", "Residential"],
              ["commercial", "Commercial"],
              ["industrial", "Industrial"],
              ["green", "Green"],
              ["mixed_use", "Mixed Use"],
            ].map(([key, label]) => (
              <div className="legendItem" key={key}>
                <i className={key} />
                <b>{label}</b>
              </div>
            ))}
          </aside>
        </div>

        <footer>
          

          <button
            className="primary"
            disabled={!environment}
            onClick={openAgentsScreen}
          >
            Next →
          </button>
        </footer>
      </main>
    </div>
  );
}
