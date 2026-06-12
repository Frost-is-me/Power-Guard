export interface Telemetry {
  id: number;
  timestamp: string;
  voltage: number;
  current: number;
  temperature: number;
}

export interface SystemLog {
  id: number;
  timestamp: string;
  event_type: string;
  severity: "WARNING" | "CRITICAL";
  description_ar: string;
  relay_triggered: boolean;
}

export interface SystemHealth {
  status: "healthy" | "degraded" | "critical";
  latest_telemetry: Telemetry | null;
  active_critical_count: number;
  active_warning_count: number;
  relay_states: Record<string, boolean>;
}

export interface RelayChannel {
  channel: number;
  state: boolean;
}

export interface ForecastPoint {
  timestamp: string;
  predicted_voltage: number;
  outage_risk: number;
}
