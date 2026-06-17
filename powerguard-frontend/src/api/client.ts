import type { ChatMessage, ChatResponse, ForecastPoint, RelayChannel, SystemHealth, SystemLog, Telemetry } from "../types";

const API = "";

export async function fetchHealth(): Promise<SystemHealth> {
  const res = await fetch(`${API}/api/status/health`);
  if (!res.ok) throw new Error("Failed to fetch health");
  return res.json();
}

export async function fetchTelemetry(hours = 1): Promise<Telemetry[]> {
  const res = await fetch(`${API}/api/analytics/telemetry?hours=${hours}&limit=500`);
  if (!res.ok) throw new Error("Failed to fetch telemetry");
  return res.json();
}

export async function fetchLogs(): Promise<SystemLog[]> {
  const res = await fetch(`${API}/api/analytics/logs?limit=30`);
  if (!res.ok) throw new Error("Failed to fetch logs");
  return res.json();
}

export async function fetchForecast(): Promise<{ summary: Record<string, unknown>; chart: ForecastPoint[] }> {
  const res = await fetch(`${API}/api/analytics/forecast`);
  if (!res.ok) throw new Error("Failed to fetch forecast");
  return res.json();
}

export async function controlRelay(channels: RelayChannel[]): Promise<void> {
  const res = await fetch(`${API}/api/status/relay`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ channels }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Relay command failed" }));
    throw new Error(err.detail || "Relay command failed");
  }
}

export async function fetchRelayStates(): Promise<{ channels: RelayChannel[]; mqtt_connected: boolean }> {
  const res = await fetch(`${API}/api/status/relay`);
  if (!res.ok) throw new Error("Failed to fetch relay states");
  return res.json();
}

export async function sendChatMessage(message: string, history: ChatMessage[]): Promise<ChatResponse> {
  const res = await fetch(`${API}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history }),
  });
  if (!res.ok) throw new Error("Failed to send chat message");
  return res.json();
}
