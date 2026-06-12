import { useCallback, useEffect, useState } from "react";
import { controlRelay, fetchForecast, fetchHealth, fetchLogs, fetchRelayStates, fetchTelemetry } from "./api/client";
import AlertsPanel from "./components/AlertsPanel";
import ForecastChart from "./components/ForecastChart";
import Header from "./components/Header";
import RelayControl from "./components/RelayControl";
import StatusCards from "./components/StatusCards";
import TelemetryChart from "./components/TelemetryChart";
import { useSocket } from "./hooks/useSocket";
import type { ForecastPoint, RelayChannel, SystemLog, Telemetry } from "./types";

export default function App() {
  const { connected, liveTelemetry, alerts: socketAlerts, relayStates, setRelayStates } = useSocket();

  const [health, setHealth] = useState({ status: "healthy", critical: 0, warning: 0 });
  const [history, setHistory] = useState<Telemetry[]>([]);
  const [logs, setLogs] = useState<SystemLog[]>([]);
  const [forecast, setForecast] = useState<ForecastPoint[]>([]);
  const [outageProb, setOutageProb] = useState<number | undefined>();
  const [mqttConnected, setMqttConnected] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [h, t, l, f, r] = await Promise.all([
        fetchHealth(),
        fetchTelemetry(1),
        fetchLogs(),
        fetchForecast(),
        fetchRelayStates(),
      ]);
      setHealth({ status: h.status, critical: h.active_critical_count, warning: h.active_warning_count });
      setHistory(t);
      setLogs(l);
      setForecast(f.chart);
      setOutageProb(f.summary.outage_probability as number | undefined);
      setMqttConnected(r.mqtt_connected);
      const mapped: Record<number, boolean> = { 1: false, 2: false, 3: false, 4: false };
      for (const ch of r.channels) mapped[ch.channel] = ch.state;
      setRelayStates(mapped);
    } catch {
      /* backend may still be starting */
    }
  }, [setRelayStates]);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 10000);
    return () => clearInterval(id);
  }, [refresh]);

  useEffect(() => {
    if (liveTelemetry) {
      setHistory((prev) => {
        const next = [...prev, liveTelemetry];
        return next.length > 500 ? next.slice(-500) : next;
      });
    }
  }, [liveTelemetry]);

  const allAlerts = [...socketAlerts, ...logs.filter(
    (l) => !socketAlerts.some((s) => s.id === l.id)
  )].slice(0, 30);

  const displayTelemetry = liveTelemetry ?? history[history.length - 1] ?? null;

  async function handleRelayToggle(channels: RelayChannel[]) {
    await controlRelay(channels);
    for (const ch of channels) {
      setRelayStates((prev) => ({ ...prev, [ch.channel]: ch.state }));
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6">
      <Header status={health.status} connected={connected} mqttConnected={mqttConnected} />

      <div className="mt-6">
        <StatusCards
          telemetry={displayTelemetry}
          criticalCount={health.critical}
          warningCount={health.warning}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <TelemetryChart data={history} />
          <ForecastChart data={forecast} outageProbability={outageProb} />
        </div>
        <div className="space-y-6">
          <RelayControl states={relayStates} onToggle={handleRelayToggle} />
          <AlertsPanel alerts={allAlerts} />
        </div>
      </div>

      <footer className="mt-8 border-t border-pg-border pt-4 text-center text-xs text-gray-500">
        PowerGuard AI — Raspberry Pi 4 Edge Device — ACS712 + DS18B20 + 4-Ch Relay
      </footer>
    </div>
  );
}
