export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Site {
  id: string;
  customer_id: string;
  name: string;
  location: string;
  timezone: string;
}

export interface Device {
  id: string;
  site_id: string;
  provider: string;
  device_type: "solar" | "battery" | "ev_charger" | "heat_pump" | "meter";
  external_id: string;
  status: "healthy" | "degraded" | "offline" | "data_quality_warning";
  last_seen_at: string | null;
}

export interface TelemetryPoint {
  timestamp: string;
  metric: string;
  value: number;
  quality: "good" | "warning" | "rejected";
}

export interface FleetSummary {
  total_devices: number;
  healthy: number;
  warning: number;
  down: number;
  solar_generation_kw: number;
  battery_discharge_kw: number;
  grid_consumption_kw: number;
  flexible_capacity_kw: number;
}

export interface ScheduleStep {
  hour: number;
  timestamp: string;
  price_eur_per_kwh: number;
  battery_power_kw: number;
  ev_power_kw: number;
  grid_power_kw: number;
  soc_percent: number;
}

export interface Command {
  id: string;
  device_id: string;
  command_type: string;
  value: number | null;
  status: string;
  result: string | null;
  requested_at: string;
  executed_at: string | null;
}

export interface OptimizationPlan {
  id: string;
  site_id: string;
  start_time: string;
  end_time: string;
  baseline_cost_eur: number;
  optimized_cost_eur: number;
  projected_savings_eur: number;
  grid_peak_reduction_pct: number;
  self_consumption_increase_pct: number;
  schedule: ScheduleStep[];
  status: string;
}

export interface AgentAction {
  id: string;
  tool_name: string;
  risk_level: string;
  input: Record<string, unknown>;
  output: Record<string, unknown>;
  approval_status: string;
  approved_by: string | null;
  created_at: string;
}

export interface Incident {
  id: string;
  device_id: string;
  severity: "low" | "medium" | "high" | "critical";
  status: "open" | "investigating" | "awaiting_approval" | "resolved" | "escalated";
  title: string;
  root_cause: string | null;
  recommended_action: string | null;
  ai_confidence: number | null;
  risk_level: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface IncidentDetail extends Incident {
  actions: AgentAction[];
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`${init?.method || "GET"} ${path} failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  fleetSummary: () => apiFetch<FleetSummary>("/api/v1/fleet/summary"),
  sites: () => apiFetch<Site[]>("/api/v1/sites"),
  site: (id: string) => apiFetch<Site>(`/api/v1/sites/${id}`),
  devices: (siteId?: string) =>
    apiFetch<Device[]>(`/api/v1/devices${siteId ? `?site_id=${siteId}` : ""}`),
  device: (id: string) => apiFetch<Device>(`/api/v1/devices/${id}`),
  deviceTelemetry: (id: string, limit = 50) =>
    apiFetch<TelemetryPoint[]>(`/api/v1/devices/${id}/telemetry?limit=${limit}`),
  deviceCommands: (id: string, limit = 20) =>
    apiFetch<Command[]>(`/api/v1/devices/${id}/commands?limit=${limit}`),
  runOptimization: (siteId: string, horizonHours = 24) =>
    apiFetch<OptimizationPlan>("/api/v1/optimization/run", {
      method: "POST",
      body: JSON.stringify({ site_id: siteId, horizon_hours: horizonHours }),
    }),
  incidents: (status?: string) =>
    apiFetch<Incident[]>(`/api/v1/incidents${status ? `?status=${status}` : ""}`),
  incident: (id: string) => apiFetch<IncidentDetail>(`/api/v1/incidents/${id}`),
  investigateIncident: (id: string) =>
    apiFetch<IncidentDetail>(`/api/v1/incidents/${id}/investigate`, { method: "POST" }),
  approveAction: (id: string, approve: boolean, approvedBy = "operator") =>
    apiFetch<IncidentDetail>(`/api/v1/incidents/${id}/approve-action`, {
      method: "POST",
      body: JSON.stringify({ approve, approved_by: approvedBy }),
    }),
  simulateOffline: (deviceId: string, failMode: "auth_error" | "timeout" = "auth_error") =>
    apiFetch(`/api/v1/devices/${deviceId}/simulate-offline?fail_mode=${failMode}`, {
      method: "POST",
    }),
  simulateOnline: (deviceId: string) =>
    apiFetch(`/api/v1/devices/${deviceId}/simulate-online`, { method: "POST" }),
};
