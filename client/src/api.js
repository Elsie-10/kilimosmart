const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');
const TOKEN_KEY = 'kilimo_access_token';

export function getStoredToken() {
  try {
    return window.localStorage.getItem(TOKEN_KEY) || '';
  } catch {
    return '';
  }
}

export function setStoredToken(token) {
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch { /* Ignore storage restrictions in private browsing. */ }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
    });
  } catch {
    throw new Error(`Cannot reach the Kilimo API at ${API_BASE}. Check that the server is running.`);
  }
  if (!response.ok) {
    if (response.status === 401) {
      setStoredToken('');
    }
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || body.message || detail;
      if (Array.isArray(detail)) detail = detail.map((item) => item.msg).join(', ');
    } catch { /* Use the status message when the server has no JSON error body. */ }
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }
  return response.status === 204 ? null : response.json();
}

// Paths and payloads follow the project's OpenAPI contract in /openapi.yml.
export const api = {
  getToken: getStoredToken,
  setToken: setStoredToken,
  logout: () => setStoredToken(''),
  health: () => request('/health'),
  farmers: () => request('/api/v1/farmers/?limit=100'),
  plots: () => request('/api/v1/plots/?limit=100'),
  createFarmer: (farmer) => request('/api/v1/farmers/', { method: 'POST', body: JSON.stringify(farmer) }),
  createPlot: (plot) => request('/api/v1/plots/', { method: 'POST', body: JSON.stringify(plot) }),
  latestScore: (plotId) => request(`/api/v1/credit-scores/plot/${plotId}/latest`),
  evaluateScore: (plotId) => request(`/api/v1/credit-scores/evaluate/${plotId}`, { method: 'POST' }),
  rollingMetrics: (plotId) => request(`/api/v1/telemetry/plot/${plotId}/rolling-metrics`),
  telemetryHistory: (plotId, limit = 20) => request(`/api/v1/telemetry/plot/${plotId}?limit=${limit}`),
  advisories: (plotId) => request(`/api/v1/advisory/plot/${plotId}`),
  evaluateAdvisory: (plotId) => request(`/api/v1/advisory/evaluate/${plotId}`, { method: 'POST' }),
  runSimulation: (plotId, scenario = 'DROUGHT', eventCount = 15) =>
    request(`/api/v1/simulation/run?plot_id=${plotId}&scenario=${encodeURIComponent(scenario)}&event_count=${eventCount}`, { method: 'POST' }),
  signup: (userData) => request('/api/v1/auth/signup', { method: 'POST', body: JSON.stringify(userData) }),
  login: (credentials) => request('/api/v1/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
  me: (token) => request('/api/v1/auth/me', token ? { headers: { Authorization: `Bearer ${token}` } } : {}),
};
