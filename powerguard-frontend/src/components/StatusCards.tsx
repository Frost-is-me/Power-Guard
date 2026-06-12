import type { Telemetry } from "../types";

interface Props {
  telemetry: Telemetry | null;
  criticalCount: number;
  warningCount: number;
}

function Card({ label, value, unit, color }: { label: string; value: string; unit: string; color: string }) {
  return (
    <div className="rounded-xl border border-pg-border bg-pg-card p-5">
      <p className="text-sm text-gray-400">{label}</p>
      <p className={`mt-1 text-3xl font-bold ${color}`}>
        {value}
        <span className="ml-1 text-lg font-normal text-gray-400">{unit}</span>
      </p>
    </div>
  );
}

function voltageColor(v: number) {
  if (v < 180 || v > 270) return "text-pg-crit";
  if (v < 200 || v > 250) return "text-pg-warn";
  return "text-pg-ok";
}

function currentColor(c: number) {
  if (c > 28) return "text-pg-crit";
  if (c > 25) return "text-pg-warn";
  return "text-pg-accent";
}

function tempColor(t: number) {
  if (t > 55) return "text-pg-crit";
  if (t > 45) return "text-pg-warn";
  return "text-pg-ok";
}

export default function StatusCards({ telemetry, criticalCount, warningCount }: Props) {
  const v = telemetry?.voltage ?? 0;
  const c = telemetry?.current ?? 0;
  const t = telemetry?.temperature ?? 0;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
      <Card label="Voltage" value={telemetry ? v.toFixed(1) : "—"} unit="V" color={telemetry ? voltageColor(v) : "text-gray-500"} />
      <Card label="Current" value={telemetry ? c.toFixed(2) : "—"} unit="A" color={telemetry ? currentColor(c) : "text-gray-500"} />
      <Card label="Temperature" value={telemetry ? t.toFixed(1) : "—"} unit="°C" color={telemetry ? tempColor(t) : "text-gray-500"} />
      <Card label="Critical Alerts" value={String(criticalCount)} unit="" color={criticalCount > 0 ? "text-pg-crit" : "text-pg-ok"} />
      <Card label="Warnings" value={String(warningCount)} unit="" color={warningCount > 0 ? "text-pg-warn" : "text-gray-400"} />
    </div>
  );
}
