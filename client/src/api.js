const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers },
    });
  } catch {
    throw new Error(`Cannot reach the Kilimo API at ${API_BASE}. Check that the server is running.`);
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || body.message || detail;
      if (Array.isArray(detail)) detail = detail.map((item) => item.msg).join(', ');
    } catch { /* Use the status message when the server has no JSON error body. */ }
    throw new Error(detail);
  }
  return response.status === 204 ? null : response.json();
}

// Paths and payloads follow the project's OpenAPI contract in /openapi.yml.
export const api = {
  health: () => request('/health'),
  farmers: () => request('/api/v1/farmers/?limit=100'),
  plots: () => request('/api/v1/plots/?limit=100'),
  createFarmer: (farmer) => request('/api/v1/farmers/', { method: 'POST', body: JSON.stringify(farmer) }),
  createPlot: (plot) => request('/api/v1/plots/', { method: 'POST', body: JSON.stringify(plot) }),
  latestScore: (plotId) => request(`/api/v1/credit-scores/plot/${plotId}/latest`),
  rollingMetrics: (plotId) => request(`/api/v1/telemetry/plot/${plotId}/rolling-metrics`),
  advisories: (plotId) => request(`/api/v1/advisory/plot/${plotId}`),
  signup: (userData) => request('/api/v1/auth/signup', { method: 'POST', body: JSON.stringify(userData) }),
  login: (credentials) => request('/api/v1/auth/login', { method: 'POST', body: JSON.stringify(credentials) }),
  me: (token) => request('/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` } }),
};
