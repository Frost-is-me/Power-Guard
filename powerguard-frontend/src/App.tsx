import { useCallback, useEffect, useState } from "react";
import { controlRelay, fetchForecast, fetchHealth, fetchLogs, fetchRelayStates, fetchTelemetry } from "./api/client";
import AlertsPanel from "./components/AlertsPanel";
import ForecastChart from "./components/ForecastChart";
import Header from "./components/Header";
import RelayControl from "./components/RelayControl";
import StatusCards from "./components/StatusCards";
import TelemetryChart from "./components/TelemetryChart";
import AIChatbot from "./components/AIChatbot";
import { useSocket } from "./hooks/useSocket";
import type { ForecastPoint, RelayChannel, SystemLog, Telemetry } from "./types";

export default function App() {
  const { connected, liveTelemetry, alerts: socketAlerts, relayStates, setRelayStates } = useSocket();

  const [activeTab, setActiveTab] = useState<"scada" | "ai">("scada");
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

      {/* Control Room Navigation Tabs */}
      <div className="mt-6 flex border-b border-slate-800">
        <button
          onClick={() => setActiveTab("scada")}
          className={`px-5 py-3 text-xs font-bold tracking-wider border-b-2 transition-all flex items-center gap-2 ${
            activeTab === "scada"
              ? "border-cyan-500 text-cyan-400 bg-cyan-950/10"
              : "border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/40"
          }`}
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 002 2h2a2 2 0 002-2z" />
          </svg>
          LIVE SCADA TELEMETRY
        </button>
        <button
          onClick={() => setActiveTab("ai")}
          className={`px-5 py-3 text-xs font-bold tracking-wider border-b-2 transition-all flex items-center gap-2 ${
            activeTab === "ai"
              ? "border-cyan-500 text-cyan-400 bg-cyan-950/10"
              : "border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/40"
          }`}
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
          AI OPERATOR TERMINAL
        </button>
      </div>

      <div className="mt-6">
        {activeTab === "scada" ? (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2 space-y-6">
              <TelemetryChart data={history} />
              <ForecastChart data={forecast} outageProbability={outageProb} />
            </div>
            <div className="space-y-6">
              <RelayControl states={relayStates} onToggle={handleRelayToggle} />
              <AlertsPanel alerts={allAlerts} />
            </div>
          </div>
        ) : (
          <AIChatbot telemetry={displayTelemetry} relayStates={relayStates} />
        )}
      </div>

      <footer className="mt-8 border-t border-slate-850 pt-4 text-center text-xs text-slate-600">
        PowerGuard AI — Raspberry Pi 4 Edge Device — ACS712 + DS18B20 + 4-Ch Relay
      </footer>
    </div>
  );
}
