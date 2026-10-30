import {
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import "./App.css";

import {
  generateEnvironment,
  getPersonas,
  validateScenario,
  runSimulation,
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


/*
  Used only for displaying land-use results.

  No Data is intentionally placed last.
*/
const LAND_USE_ORDER = [
  ["residential", "Residential"],
  ["commercial", "Commercial"],
  ["industrial", "Industrial"],
  ["green", "Green"],
  ["mixed_use", "Mixed Use"],
  ["no_data", "No Data"],
];


function formatPersona(value) {
  return value
    .split("_")
    .map(
      (word) =>
        word[0].toUpperCase() +
        word.slice(1)
    )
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
          <button
            className={
              screen === 1
                ? "active"
                : ""
            }
          >
            Environment
          </button>

          <button
            className={
              screen === 2
                ? "active"
                : ""
            }
          >
            Agents
          </button>

          <button
            className={
              screen === 3
                ? "active"
                : ""
            }
            disabled={screen < 3}
          >
            Simulation
          </button>

          <button
            className={
              screen === 4
                ? "active"
                : ""
            }
            disabled={screen < 4}
          >
            Results
          </button>
        </nav>
      </div>
    </aside>
  );
}


function Header({ screen }) {
  const title =
    screen === 1
      ? "Environment Setup"
      : screen === 2
      ? "Agent Configuration"
      : screen === 3
      ? "Simulation Progress"
      : "Simulation Results";


  const description =
    screen === 1
      ? "Upload the city map and generate the initial simulation environment."
      : screen === 2
      ? "Assign agents to districts, choose your urban preferences and cultural rates."
      : screen === 3
      ? "Watch the city evolve round by round."
      : "Compare the initial and final city and review the simulation results.";


  return (
    <header className="topbar">
      <div>
        <h2>{title}</h2>

        <p>
          {description}
        </p>
      </div>

      <div className="steps">
        <span
          className={
            screen >= 1
              ? "current"
              : ""
          }
        >
          1
          <small>
            Environment
          </small>
        </span>

        <span
          className={
            screen >= 2
              ? "current"
              : ""
          }
        >
          2
          <small>
            Agents
          </small>
        </span>

        <span
          className={
            screen >= 3
              ? "current"
              : ""
          }
        >
          3
          <small>
            Simulation
          </small>
        </span>

        <span
          className={
            screen >= 4
              ? "current"
              : ""
          }
        >
          4
          <small>
            Results
          </small>
        </span>
      </div>
    </header>
  );
}


export default function App() {
  const inputRef = useRef(null);

  const [screen, setScreen] =
    useState(1);


  /*
    Environment screen state
  */

  const [file, setFile] =
    useState(null);

 

  const [
    environment,
    setEnvironment,
  ] = useState(null);

  const [status, setStatus] =
    useState("idle");

  const [error, setError] =
    useState("");


  /*
    Agent screen state
  */

  const [
    personas,
    setPersonas,
  ] = useState([]);

  const [
    agents,
    setAgents,
  ] = useState([]);

  const [
    selectedAgentId,
    setSelectedAgentId,
  ] = useState(0);

  const [
    userCriteriaWeights,
    setUserCriteriaWeights,
  ] = useState({
    ...DEFAULT_USER_WEIGHTS,
  });

  const [
    scenarioStatus,
    setScenarioStatus,
  ] = useState("");

  const [
    scenarioError,
    setScenarioError,
  ] = useState("");


  /*
    Simulation / Results state
  */

  const [
    simulationStatus,
    setSimulationStatus,
  ] = useState("idle");

  const [
    simulationData,
    setSimulationData,
  ] = useState(null);

  const [
    currentRound,
    setCurrentRound,
  ] = useState(0);

  const [
    isPlaying,
    setIsPlaying,
  ] = useState(false);

  const [
    simulationError,
    setSimulationError,
  ] = useState("");


  /*
    Automatically move through the
    simulation rounds.
  */

  useEffect(() => {
    if (
      screen !== 3 ||
      simulationStatus !== "complete" ||
      !isPlaying ||
      !simulationData
        ?.round_states
        ?.length
    ) {
      return;
    }

    const lastRoundIndex =
      simulationData
        .round_states
        .length - 1;

    if (
      currentRound >=
      lastRoundIndex
    ) {
      setIsPlaying(false);
      return;
    }

    const timer =
      setTimeout(() => {
        setCurrentRound(
          (round) =>
            round + 1
        );
      }, 1000);

    return () =>
      clearTimeout(timer);

  }, [
    screen,
    simulationStatus,
    isPlaying,
    currentRound,
    simulationData,
  ]);


  /*
    Environment setup
  */

  async function useFile(
    selected
  ) {
    if (!selected) return;

    const lower =
      selected.name.toLowerCase();

    if (
      !lower.endsWith(".osm") &&
      !lower.endsWith(".xml")
    ) {
      setError(
        "Please upload an .osm or .xml file."
      );

      return;
    }

    setError("");

    setFile(selected);

    

    setStatus("loading");

    try {
      const result =
        await generateEnvironment(
          selected
        );

      setEnvironment(result);

      setStatus("success");

    } catch (e) {
      setEnvironment(null);

      setStatus("error");

      setError(
        e.message ||
          "Could not generate the environment."
      );
    }
  }


  async function openAgentsScreen() {
    try {
      const result =
        await getPersonas();

      setPersonas(
        result.personas
      );

      setAgents(
        result.personas.map(
          (
            persona,
            index
          ) => ({
            agent_id: index,

            agent_type:
              persona.agent_type,

            district_id:
              index,

            influence_rate:
              0.5,

            resistance_rate:
              0.5,
          })
        )
      );

      setSelectedAgentId(0);

      setUserCriteriaWeights({
        ...DEFAULT_USER_WEIGHTS,
      });

      setScreen(2);

    } catch (e) {
      setError(
        e.message ||
          "Could not load agent personalities."
      );
    }
  }


  /*
    Agent configuration
  */

  function updateAgent(
    agentId,
    updates
  ) {
    setAgents(
      (current) =>
        current.map(
          (agent) =>
            agent.agent_id ===
            agentId
              ? {
                  ...agent,
                  ...updates,
                }
              : agent
        )
    );

    setScenarioStatus("");

    setScenarioError("");
  }


  function changeAgentDistrict(
    agentId,
    newDistrictId
  ) {
    setAgents(
      (current) => {
        const selectedAgent =
          current.find(
            (agent) =>
              agent.agent_id ===
              agentId
          );

        const otherAgent =
          current.find(
            (agent) =>
              agent.agent_id !==
                agentId &&
              agent.district_id ===
                newDistrictId
          );

        return current.map(
          (agent) => {
            if (
              agent.agent_id ===
              agentId
            ) {
              return {
                ...agent,
                district_id:
                  newDistrictId,
              };
            }

            if (
              otherAgent &&
              agent.agent_id ===
                otherAgent.agent_id
            ) {
              return {
                ...agent,

                district_id:
                  selectedAgent
                    .district_id,
              };
            }

            return agent;
          }
        );
      }
    );

    setScenarioStatus("");

    setScenarioError("");
  }


  function updateUserWeight(
    criterion,
    rawValue
  ) {
    const otherWeightsTotal =
      Object.entries(
        userCriteriaWeights
      )
        .filter(
          ([key]) =>
            key !== criterion
        )
        .reduce(
          (
            sum,
            [, value]
          ) =>
            sum +
            Number(value),
          0
        );

    const maxAllowed =
      Math.max(
        0,
        1 -
          otherWeightsTotal
      );

    const requestedValue =
      Number(rawValue);

    const value =
      Math.max(
        0,
        Math.min(
          maxAllowed,
          requestedValue
        )
      );

    setUserCriteriaWeights(
      (current) => ({
        ...current,
        [criterion]:
          value,
      })
    );

    setScenarioStatus("");

    setScenarioError("");
  }


  function districtUsedByOtherAgent(
    districtId,
    currentAgentId
  ) {
    return agents.some(
      (agent) =>
        agent.agent_id !==
          currentAgentId &&
        agent.district_id ===
          districtId
    );
  }


  const selectedAgent =
    agents.find(
      (agent) =>
        agent.agent_id ===
        selectedAgentId
    ) || null;


  const userWeightSum =
    useMemo(() => {
      return Object.values(
        userCriteriaWeights
      ).reduce(
        (
          sum,
          value
        ) =>
          sum +
          Number(value),
        0
      );
    }, [
      userCriteriaWeights,
    ]);


  function allWeightSumsValid() {
    return (
      Math.abs(
        userWeightSum - 1
      ) < 0.000001
    );
  }


  function buildAgentPayload() {
    const districtToAgent =
      {};

    for (
      const agent of agents
    ) {
      districtToAgent[
        agent.district_id
      ] = agent.agent_id;
    }


    return agents.map(
      (agent) => {
        const neighboringDistricts =
          environment
            .district_neighbors?.[
            String(
              agent.district_id
            )
          ] || [];


        const neighborIds =
          neighboringDistricts
            .map(
              (districtId) =>
                districtToAgent[
                  districtId
                ]
            )
            .filter(
              (agentId) =>
                agentId !==
                  undefined &&
                agentId !== null
            );


        return {
          ...agent,

          user_criteria_weights:
            {
              ...userCriteriaWeights,
            },

          neighbor_ids:
            [
              ...new Set(
                neighborIds
              ),
            ].sort(
              (a, b) =>
                a - b
            ),
        };
      }
    );
  }


  /*
    Validate scenario and then run
    the complete simulation.
  */

  async function handleValidateScenario() {
    setScenarioError("");

    setScenarioStatus(
      "validating"
    );


    const payload = {
      map_source:
        environment.map_source,

      agents:
        buildAgentPayload(),
    };


    try {
      const validationResult =
        await validateScenario(
          payload
        );


      if (
        !validationResult.valid
      ) {
        return;
      }


      setScenarioStatus(
        "valid"
      );


      /*
        Open the simulation page
        while the backend runs.
      */

      setScreen(3);

      setSimulationStatus(
        "running"
      );

      setSimulationError("");

      setSimulationData(null);

      setCurrentRound(0);

      setIsPlaying(false);


      try {
        const result =
          await runSimulation(
            payload
          );


        setSimulationData(
          result
        );

        setCurrentRound(0);

        setSimulationStatus(
          "complete"
        );

        setIsPlaying(true);

      } catch (e) {
        setSimulationStatus(
          "error"
        );

        setSimulationError(
          e.message ||
            "Simulation failed."
        );
      }

    } catch (e) {
      setScenarioStatus(
        "error"
      );

      setScenarioError(
        e.message ||
          "Scenario validation failed."
      );
    }
  }


  /*
    ====================================
    SCREEN 4
    FINAL RESULTS
    ====================================
  */

  if (screen === 4) {
    return (
      <div className="shell">

        <Sidebar
          screen={4}
        />


        <main>

          <Header
            screen={4}
          />


          {/* BEFORE AND AFTER MAPS */}

          <section className="card">

            <h3>
              City Evolution
            </h3>

            


            <div className="before-after-grid">

              <div className="result-map">

                <h4>
                  Initial City
                </h4>

                <img
                  src={
                    simulationData
                      ?.results
                      ?.initial_map
                  }
                  alt="Initial city"
                />

              </div>


              <div className="result-map">

                <h4>
                  Final City
                </h4>

                <img
                  src={
                    simulationData
                      ?.results
                      ?.final_map
                  }
                  alt="Final city"
                />

              </div>

            </div>

          </section>


          {/* FINAL RESULT FIGURES */}

          <section className="result-figures">

            <div className="card result-figure">

              <h3>
                Spatial Clustering
              </h3>

              {
                simulationData
                  ?.figures
                  ?.clustering_figure && (
                  <img
                    src={
                      simulationData
                        .figures
                        .clustering_figure
                    }
                    alt="Clustering evolution"
                  />
                )
              }

            </div>


            <div className="card result-figure">

              <h3>
                Land-Use Distribution
              </h3>

              {
                simulationData
                  ?.figures
                  ?.land_use_figure && (
                  <img
                    src={
                      simulationData
                        .figures
                        .land_use_figure
                    }
                    alt="Land-use distribution change"
                  />
                )
              }

            </div>

          </section>


          <footer>

            <button
              className="secondary"
              onClick={() =>
                setScreen(3)
              }
            >
              ← Back to Simulation
            </button>

          </footer>

        </main>

      </div>
    );
  }


  /*
    ====================================
    SCREEN 3
    SIMULATION PROGRESS
    ====================================
  */

  if (screen === 3) {

    const roundStates =
      simulationData
        ?.round_states || [];


    const roundState =
      roundStates[
        currentRound
      ];


    const finalRound =
      roundStates.length > 0 &&
      currentRound ===
        roundStates.length - 1;


    const progress =
      roundStates.length > 1
        ? (
            currentRound /
            (
              roundStates.length -
              1
            )
          ) * 100
        : 0;


    return (
      <div className="shell">

        <Sidebar
          screen={3}
        />


        <main>

          <Header
            screen={3}
          />


          {
            simulationStatus ===
              "running" && (
              <section className="card simulation-loading">

                <div className="spinner" />

                <h3>
                  Running Simulation
                </h3>

                <p>
                  Generating the city evolution...
                </p>

              </section>
            )
          }


          {
            simulationStatus ===
              "error" && (
              <p className="scenario-message error">
                {simulationError}
              </p>
            )
          }


          {
            simulationStatus ===
              "complete" &&
            roundState && (
              <>

                {/* ROUND PROGRESS */}

                <section className="simulation-progress-card">

                  <div className="simulation-progress-top">

                    <strong>
                      Round{" "}
                      {roundState.round}
                      {" / "}
                      {simulationData.rounds}
                    </strong>

                    <span>
                      {Math.round(
                        progress
                      )}
                      %
                    </span>

                  </div>


                  <div className="progress-track">

                    <div
                      className="progress-fill"
                      style={{
                        width:
                          `${progress}%`,
                      }}
                    />

                  </div>

                </section>


                <div className="results-layout">


                  {/* ROUND CITY MAP */}

                  <section className="card round-map-card">

                    <div className="titleRow">

                      <h3>
                        City State - Round{" "}
                        {roundState.round}
                      </h3>

                    </div>


                    <div className="round-map">

                      <img
                        src={
                          roundState
                            .map_url
                        }
                        alt={
                          `City state round ${roundState.round}`
                        }
                      />

                    </div>

                  </section>


                  {/* ROUND METRICS */}

                  <aside className="round-metrics">


                    <section className="card">

                      <h3>
                        Round Metrics
                      </h3>


                      <div className="metric-box">

                        <span>
                          Clustering Index
                        </span>

                        <strong>
                          {
                            roundState
                              .clustering
                              .toFixed(3)
                          }
                        </strong>

                      </div>

                    </section>


                    <section className="card">

                      <h3>
                        Land-Use Distribution
                      </h3>


                      <div className="land-use-results">

                        {
                          LAND_USE_ORDER.map(
                            (
                              [
                                key,
                                label,
                              ]
                            ) => (

                              <div
                                className="land-use-result"
                                key={key}
                              >

                                <span>
                                  {label}
                                </span>


                                <strong>
                                  {
                                    (
                                      roundState
                                        .land_use_distribution?.[
                                        key
                                      ] || 0
                                    ).toFixed(
                                      1
                                    )
                                  }
                                  %
                                </strong>

                              </div>

                            )
                          )
                        }

                      </div>

                    </section>

                  </aside>

                </div>


                {/* PLAYBACK CONTROLS */}

                <div className="simulation-controls">


                  <button
                    className="secondary"
                    disabled={
                      currentRound === 0
                    }
                    onClick={() => {

                      setIsPlaying(
                        false
                      );

                      setCurrentRound(
                        (round) =>
                          Math.max(
                            0,
                            round - 1
                          )
                      );

                    }}
                  >
                    ← Previous
                  </button>


                  {
                    !finalRound && (
                      <button
                        className="secondary"
                        onClick={() =>
                          setIsPlaying(
                            (
                              playing
                            ) =>
                              !playing
                          )
                        }
                      >
                        {
                          isPlaying
                            ? "Pause"
                            : "Resume"
                        }
                      </button>
                    )
                  }


                  {
                    !finalRound ? (

                      <button
                        className="primary"
                        onClick={() => {

                          setIsPlaying(
                            false
                          );

                          setCurrentRound(
                            (round) =>
                              Math.min(
                                roundStates.length -
                                  1,
                                round + 1
                              )
                          );

                        }}
                      >
                        Next →
                      </button>

                    ) : (

                      <button
                        className="primary"
                        onClick={() =>
                          setScreen(4)
                        }
                      >
                        View Results →
                      </button>

                    )
                  }

                </div>

              </>
            )
          }

        </main>

      </div>
    );
  }


  /*
    ====================================
    SCREEN 2
    AGENT CONFIGURATION
    ====================================
  */

  if (screen === 2) {

    return (
      <div className="shell">

        <Sidebar
          screen={2}
        />


        <main>

          <Header
            screen={2}
          />


          <div className="agent-layout">


            <section className="card district-map-card">

              <h3>
                District Map
              </h3>

              {/*<p className="section-help">
                Use the map to see where each district is located before assigning agents.
              </p>*/ }

              <div className="agent-map-preview">

                {
                  environment
                    ?.preview_url && (

                    <img
                      src={
                        environment
                          .preview_url
                      }
                      alt="District map preview"
                    />

                  )
                }

              </div>

            </section>


            <section className="card agents-card">

              <h3>
                Agent Configuration
              </h3>

              


              <div className="agent-list">

                {
                  agents.map(
                    (agent) => (

                      <div
                        key={
                          agent.agent_id
                        }
                        className={
                          `agent-row ${
                            selectedAgentId ===
                            agent.agent_id
                              ? "selected"
                              : ""
                          }`
                        }
                        onClick={() =>
                          setSelectedAgentId(
                            agent.agent_id
                          )
                        }
                      >


                        <div className="agent-name">

                          <strong>
                            {
                              formatPersona(
                                agent.agent_type
                              )
                            }
                          </strong>


                        </div>


                        <label>

                          Resistance

                          <div className="rate-control">

                            <input
                              type="range"
                              min="0"
                              max="1"
                              step="0.01"
                              value={
                                agent
                                  .resistance_rate
                              }
                              onClick={
                                (e) =>
                                  e.stopPropagation()
                              }
                              onChange={
                                (e) =>
                                  updateAgent(
                                    agent.agent_id,
                                    {
                                      resistance_rate:
                                        Number(
                                          e.target
                                            .value
                                        ),
                                    }
                                  )
                              }
                            />

                            <span>
                              {
                                agent
                                  .resistance_rate
                                  .toFixed(
                                    2
                                  )
                              }
                            </span>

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
                              value={
                                agent
                                  .influence_rate
                              }
                              onClick={
                                (e) =>
                                  e.stopPropagation()
                              }
                              onChange={
                                (e) =>
                                  updateAgent(
                                    agent.agent_id,
                                    {
                                      influence_rate:
                                        Number(
                                          e.target
                                            .value
                                        ),
                                    }
                                  )
                              }
                            />

                            <span>
                              {
                                agent
                                  .influence_rate
                                  .toFixed(
                                    2
                                  )
                              }
                            </span>

                          </div>

                        </label>


                        <label>

                          District

                          <select
                            value={
                              agent
                                .district_id
                            }
                            onChange={
                              (e) =>
                                changeAgentDistrict(
                                  agent.agent_id,
                                  Number(
                                    e.target
                                      .value
                                  )
                                )
                            }
                          >

                            {
                              Array.from(
                                {
                                  length:
                                    environment
                                      .num_districts,
                                },
                                (
                                  _,
                                  districtId
                                ) => (

                                  <option
                                    key={
                                      districtId
                                    }
                                    value={
                                      districtId
                                    }
                                  >
                                    District{" "}
                                    {
                                      districtId
                                    }
                                  </option>

                                )
                              )
                            }

                          </select>

                        </label>

                      </div>

                    )
                  )
                }

              </div>

            </section>


            <section className="card priorities-card">

              <h3>
                Set Your Urban Criteria Preferences
              </h3>

              


              <div className="criteria-list">

                {
                  CRITERIA.map(
                    (
                      [
                        criterion,
                        label,
                      ]
                    ) => (

                      <label
                        className="criterion-row"
                        key={
                          criterion
                        }
                      >

                        <span>
                          {label}
                        </span>


                        <input
                          type="range"
                          min="0"
                          max={
                            Math.max(
                              0,
                              1 -
                                Object.entries(
                                  userCriteriaWeights
                                )
                                  .filter(
                                    (
                                      [
                                        key,
                                      ]
                                    ) =>
                                      key !==
                                      criterion
                                  )
                                  .reduce(
                                    (
                                      sum,
                                      [
                                        ,
                                        value,
                                      ]
                                    ) =>
                                      sum +
                                      Number(
                                        value
                                      ),
                                    0
                                  )
                            )
                          }
                          step="0.01"
                          value={
                            userCriteriaWeights[
                              criterion
                            ]
                          }
                          onChange={
                            (e) =>
                              updateUserWeight(
                                criterion,
                                e.target
                                  .value
                              )
                          }
                        />


                        <input
                          className="number-input"
                          type="number"
                          min="0"
                          max={
                            Math.max(
                              0,
                              1 -
                                Object.entries(
                                  userCriteriaWeights
                                )
                                  .filter(
                                    (
                                      [
                                        key,
                                      ]
                                    ) =>
                                      key !==
                                      criterion
                                  )
                                  .reduce(
                                    (
                                      sum,
                                      [
                                        ,
                                        value,
                                      ]
                                    ) =>
                                      sum +
                                      Number(
                                        value
                                      ),
                                    0
                                  )
                            )
                          }
                          step="0.01"
                          value={
                            userCriteriaWeights[
                              criterion
                            ]
                          }
                          onChange={
                            (e) =>
                              updateUserWeight(
                                criterion,
                                e.target
                                  .value
                              )
                          }
                        />

                      </label>

                    )
                  )
                }

              </div>


              <div
                className={
                  `sum-box ${
                    Math.abs(
                      userWeightSum -
                        1
                    ) <
                    0.000001
                      ? "valid"
                      : "invalid"
                  }`
                }
              >

                {
                  Math.abs(
                    userWeightSum -
                      1
                  ) <
                  0.000001

                    ? "Total allocated: 1.00 ✓"

                    : `Remaining weight: ${Math.max(
                        0,
                        1 -
                          userWeightSum
                      ).toFixed(
                        2
                      )}`
                }

              </div>

            </section>

          </div>


          {
            scenarioError && (
              <p className="scenario-message error">
                {
                  scenarioError
                }
              </p>
            )
          }


          {
            scenarioStatus ===
              "valid" && (
              <p className="scenario-message success">
                Scenario configuration is valid.
              </p>
            )
          }


          <footer>

            <button
              className="secondary"
              onClick={() =>
                setScreen(1)
              }
            >
              ← Back
            </button>


            <button
              className="primary"
              disabled={
                !allWeightSumsValid() ||
                scenarioStatus ===
                  "validating"
              }
              onClick={
                handleValidateScenario
              }
            >
              {
                scenarioStatus ===
                  "validating"
                  ? "Validating..."
                  : "Validate & Continue →"
              }
            </button>

          </footer>

        </main>

      </div>
    );
  }


  /*
    ====================================
    SCREEN 1
    ENVIRONMENT SETUP
    ====================================
  */

  return (
    <div className="shell">

      <Sidebar
        screen={1}
      />


      <main>

        <Header
          screen={1}
        />


        <div className="layout">


          <div className="left">


            <section className="card">

              <h3>
                Upload Your Map
              </h3>


              <div
                className="drop"
                onDragOver={
                  (e) =>
                    e.preventDefault()
                }
                onDrop={
                  (e) => {
                    e.preventDefault();

                    useFile(
                      e.dataTransfer
                        .files?.[0]
                    );
                  }
                }
              >

                <div className="uploadIcon">
                  ⇩
                </div>

                <strong>
                  Drag or drop map file here
                </strong>

                <span>
                  or
                </span>


                <button
                  className="primary"
                  onClick={() =>
                    inputRef
                      .current
                      ?.click()
                  }
                >
                  Browse File
                </button>


                <input
                  ref={
                    inputRef
                  }
                  hidden
                  type="file"
                  accept=".osm,.xml"
                  onChange={
                    (e) =>
                      useFile(
                        e.target
                          .files?.[0]
                      )
                  }
                />


                <small>
                  {
                    file
                      ? file.name
                      : "No map selected"
                  }
                </small>

              </div>


              {
                error && (
                  <p className="error">
                    {error}
                  </p>
                )
              }

            </section>


            
          </div>


          <section className="card previewCard">

            <div className="titleRow">

              <h3>
                Environment Generated
              </h3>


              {
                environment && (
                  <span className="badge">
                    Ready
                  </span>
                )
              }

            </div>


            <div className="preview">

              {
                status ===
                  "loading" && (
                  <div className="center">

                    <div className="spinner" />

                    <b>
                      Generating environment...
                    </b>

                  </div>
                )
              }


              {
                status !==
                  "loading" &&
                !environment && (

                  <div className="center">

                    <b>
                      No environment generated yet
                    </b>

                    <p>
                      Upload an OSM file to preview the city.
                    </p>

                  </div>

                )
              }


              {
                environment
                  ?.preview_url && (

                  <img
                    src={
                      environment
                        .preview_url
                    }
                    alt="Generated city environment"
                  />

                )
              }

            </div>

          </section>


          <aside className="card legend">

            <h3>
              Land Use Categories
            </h3>


            {
              [
                [
                  "residential",
                  "Residential",
                ],
                [
                  "commercial",
                  "Commercial",
                ],
                [
                  "industrial",
                  "Industrial",
                ],
                [
                  "green",
                  "Green",
                ],
                [
                  "mixed_use",
                  "Mixed Use",
                ],
              ].map(
                (
                  [
                    key,
                    label,
                  ]
                ) => (

                  <div
                    className="legendItem"
                    key={key}
                  >

                    <i
                      className={
                        key
                      }
                    />

                    <b>
                      {label}
                    </b>

                  </div>

                )
              )
            }

          </aside>

        </div>


        <footer>

          <button
            className="primary"
            disabled={
              !environment
            }
            onClick={
              openAgentsScreen
            }
          >
            Next →
          </button>

        </footer>

      </main>

    </div>
  );
}