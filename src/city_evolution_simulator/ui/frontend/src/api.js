const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function errorMessage(response, fallback) {
  try {
    const data = await response.json();
    return data.detail || data.message || fallback;
  } catch {
    return fallback;
  }
}

export async function generateEnvironment(file) {
  const body = new FormData();
  body.append("map_file", file);

  const response = await fetch(
    `${API_BASE}/api/environment/generate`,
    {
      method: "POST",
      body,
    }
  );

  if (!response.ok) {
    throw new Error(
      await errorMessage(
        response,
        "Environment generation failed."
      )
    );
  }

  return response.json();
}

export async function getPersonas() {
  const response = await fetch(
    `${API_BASE}/api/agents/personas`
  );

  if (!response.ok) {
    throw new Error(
      await errorMessage(
        response,
        "Could not load agent personalities."
      )
    );
  }

  return response.json();
}

export async function validateScenario(payload) {
  const response = await fetch(
    `${API_BASE}/api/scenario/validate`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }
  );

  if (!response.ok) {
    throw new Error(
      await errorMessage(
        response,
        "Scenario validation failed."
      )
    );
  }

  return response.json();
}

export async function runSimulation(payload) {
  const response = await fetch(
    `${API_BASE}/api/simulation/run`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }
  );

  if (!response.ok) {
    throw new Error(
      await errorMessage(
        response,
        "Simulation failed."
      )
    );
  }

  return response.json();
}