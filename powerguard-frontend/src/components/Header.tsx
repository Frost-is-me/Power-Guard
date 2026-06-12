interface Props {
  status: string;
  connected: boolean;
  mqttConnected?: boolean;
}

const statusColors: Record<string, string> = {
  healthy: "text-pg-ok border-pg-ok/40 bg-pg-ok/10",
  degraded: "text-pg-warn border-pg-warn/40 bg-pg-warn/10",
  critical: "text-pg-crit border-pg-crit/40 bg-pg-crit/10",
};

export default function Header({ status, connected, mqttConnected }: Props) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-pg-border pb-6">
      <div>
        <div className="flex items-center gap-3">
          <span className="text-3xl">⚡</span>
          <div>
            <h1 className="text-2xl font-bold tracking-tight">PowerGuard AI</h1>
            <p className="text-sm text-gray-400">NURAI 2026 — Smart Grid Protection</p>
          </div>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <span className={`rounded-full border px-3 py-1 text-sm font-medium capitalize ${statusColors[status] || statusColors.healthy}`}>
          {status}
        </span>
        <span className={`rounded-full border px-3 py-1 text-xs ${connected ? "border-pg-ok/40 text-pg-ok" : "border-pg-crit/40 text-pg-crit"}`}>
          WS {connected ? "Connected" : "Disconnected"}
        </span>
        {mqttConnected !== undefined && (
          <span className={`rounded-full border px-3 py-1 text-xs ${mqttConnected ? "border-pg-ok/40 text-pg-ok" : "border-pg-warn/40 text-pg-warn"}`}>
            MQTT {mqttConnected ? "OK" : "Offline"}
          </span>
        )}
      </div>
    </header>
  );
}
