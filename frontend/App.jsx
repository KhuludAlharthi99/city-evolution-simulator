import { useState } from "react";
import "./App.css";

const PERSONAS = [
  "economic_growth",
  "residential_wellbeing",
  "mobility_oriented",
  "green",
  "industrial_productivity",
];

const CRITERIA = ["E", "P", "A", "L", "S"];
const DISTRICTS = 5;

function createAgent(id) {
  return {
    id,
    district: String(id),
    persona: PERSONAS[id],
    influence: 0.5,
    resistance: 0.5,
    weights: { E: 0.2, P: 0.2, A: 0.2, L: 0.2, S: 0.2 },
  };
}

export default function App() {
  const [mapFile, setMapFile] = useState(null);
  const [rounds, setRounds] = useState("30");
  const [agents, setAgents] = useState(() =>
    Array.from({ length: DISTRICTS }, (_, i) => createAgent(i))
  );
  const [error, setError] = useState("");
  const [results, setResults] = useState(false);

  function updateAgent(index, key, value) {
    setAgents((current) =>
      current.map((agent, i) =>
        i === index ? { ...agent, [key]: value } : agent
      )
    );
  }

  function updateWeight(index, criterion, value) {
    setAgents((current) =>
      current.map((agent, i) =>
        i === index
          ? {
              ...agent,
              weights: { ...agent.weights, [criterion]: value },
            }
          : agent
      )
    );
  }

  function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setResults(false);

    if (!mapFile) {
      setError("Please upload an OSM or XML map file.");
      return;
    }

    if (!Number.isInteger(Number(rounds)) || Number(rounds) < 1 || Number(rounds) > 100) {
      setError("Rounds must be between 1 and 100.");
      return;
    }

    const districts = agents.map((agent) => agent.district);
    if (new Set(districts).size !== DISTRICTS || districts.some((d) => d === "")) {
      setError("Each agent must be assigned to a different district.");
      return;
    }

    const personas = agents.map((agent) => agent.persona);
    if (new Set(personas).size !== personas.length) {
      setError("Each agent must have a different personality.");
      return;
    }

    for (const agent of agents) {
      if (
        !Number.isFinite(Number(agent.influence)) ||
        Number(agent.influence) < 0 ||
        Number(agent.influence) > 1 ||
        !Number.isFinite(Number(agent.resistance)) ||
        Number(agent.resistance) < 0 ||
        Number(agent.resistance) > 1
      ) {
        setError("Influence and resistance must be between 0 and 1.");
        return;
      }

      const values = Object.values(agent.weights).map(Number);
      if (
        values.some((value) => !Number.isFinite(value) || value < 0 || value > 1) ||
        Math.abs(values.reduce((sum, value) => sum + value, 0) - 1) > 0.000001
      ) {
        setError("Each agent's E/P/A/L/S weights must be between 0 and 1 and sum to 1.");
        return;
      }
    }

    setResults(true);
  }

  return (
    <main className="app">
      <header className="app-header">
        <p className="eyebrow">URBAN PLANNING SIMULATOR</p>
        <h1>City Evolution</h1>
        <p>Configure a city map and agent settings before simulation.</p>
      </header>

      <form onSubmit={handleSubmit}>
        <section className="panel">
          <h2>01 — City Map</h2>
          <p className="help-text">Upload an OSM or XML map file.</p>
          <label htmlFor="mapFile">Map file *</label>
          <input
            id="mapFile"
            type="file"
            accept=".osm,.xml"
            required
            onChange={(event) => {
              const file = event.target.files?.[0] || null;
              setMapFile(file);
              setResults(false);
            }}
          />
          {mapFile && <p className="help-text">Selected: {mapFile.name}</p>}
        </section>

        <section className="panel">
          <h2>02 — Simulation Settings</h2>
          <label htmlFor="rounds">Number of rounds *</label>
          <input
            id="rounds"
            type="number"
            min="1"
            max="100"
            required
            value={rounds}
            onChange={(event) => setRounds(event.target.value)}
          />
          <p className="help-text">
            Configure one agent for each of the five districts.
          </p>
        </section>

        <section className="panel">
          <h2>03 — Agent and District Assignment</h2>

          {agents.map((agent, index) => (
            <article className="agent-card" key={agent.id}>
              <h3>Agent {agent.id + 1}</h3>

              <label htmlFor={`district-${agent.id}`}>District *</label>
              <select
                id={`district-${agent.id}`}
                value={agent.district}
                onChange={(event) =>
                  updateAgent(index, "district", event.target.value)
                }
              >
                {Array.from({ length: DISTRICTS }, (_, i) => (
                  <option key={i} value={String(i)}>
                    District {i + 1}
                  </option>
                ))}
              </select>

              <label htmlFor={`persona-${agent.id}`}>Personality *</label>
              <select
                id={`persona-${agent.id}`}
                value={agent.persona}
                onChange={(event) =>
                  updateAgent(index, "persona", event.target.value)
                }
              >
                {PERSONAS.map((persona) => (
                  <option key={persona} value={persona}>
                    {persona.replaceAll("_", " ")}
                  </option>
                ))}
              </select>

              <div className="form-grid">
                <div>
                  <label htmlFor={`influence-${agent.id}`}>
                    Influence rate (0–1)
                  </label>
                  <input
                    id={`influence-${agent.id}`}
                    type="number"
                    min="0"
                    max="1"
                    step="0.1"
                    required
                    value={agent.influence}
                    onChange={(event) =>
                      updateAgent(index, "influence", event.target.value)
                    }
                  />
                </div>
                <div>
                  <label htmlFor={`resistance-${agent.id}`}>
                    Resistance rate (0–1)
                  </label>
                  <input
                    id={`resistance-${agent.id}`}
                    type="number"
                    min="0"
                    max="1"
                    step="0.1"
                    required
                    value={agent.resistance}
                    onChange={(event) =>
                      updateAgent(index, "resistance", event.target.value)
                    }
                  />
                </div>
              </div>

              <h4>Criteria weights</h4>
              <p className="help-text">
                Values must be between 0 and 1 and total 1.
              </p>

              <div className="form-grid">
                {CRITERIA.map((criterion) => (
                  <div key={criterion}>
                    <label htmlFor={`weight-${agent.id}-${criterion}`}>
                      {criterion} weight
                    </label>
                    <input
                      id={`weight-${agent.id}-${criterion}`}
                      type="number"
                      min="0"
                      max="1"
                      step="0.05"
                      required
                      value={agent.weights[criterion]}
                      onChange={(event) =>
                        updateWeight(index, criterion, event.target.value)
                      }
                    />
                  </div>
                ))}
              </div>

              <p className="help-text">
                Current weight total:{" "}
                {CRITERIA.reduce(
                  (sum, key) => sum + Number(agent.weights[key] || 0),
                  0
                ).toFixed(2)}
              </p>
            </article>
          ))}
        </section>

        {error && (
          <p className="status-message error-message" role="alert">
            {error}
          </p>
        )}

        <button className="primary-button" type="submit">
          Run Simulation
        </button>
      </form>

      {results && (
        <section className="panel results-panel" aria-live="polite">
          <h2>04 — Results</h2>
          <p>
            Input validation passed. The results layout is ready for simulation
            output.
          </p>
          <div className="form-grid">
            <div className="result-card">
              <h3>Map Visualization</h3>
              <p className="help-text">Map results placeholder</p>
            </div>
            <div className="result-card">
              <h3>Charts</h3>
              <p className="help-text">Simulation charts placeholder</p>
            </div>
            <div className="result-card">
              <h3>Summary</h3>
              <p className="help-text">Summary metrics placeholder</p>
            </div>
          </div>
          <p className="help-text">
            This frontend currently validates inputs only. It does not execute
            the Python simulation or generate real results.
          </p>
        </section>
      )}

      <footer>City Evolution Simulator · User Interface Module</footer>
    </main>
  );
}
