import {
  Area, AreaChart, CartesianGrid,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { ForecastPoint } from "../types";

interface Props {
  data: ForecastPoint[];
  outageProbability?: number;
}

export default function ForecastChart({ data, outageProbability }: Props) {
  const chartData = data.map((d) => ({
    time: new Date(d.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    risk: Math.round(d.outage_risk * 100),
    voltage: d.predicted_voltage,
  }));

  return (
    <div className="rounded-xl border border-pg-border bg-pg-card p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold">Outage Forecast (24h)</h2>
        {outageProbability !== undefined && (
          <span className="text-sm text-gray-400">
            Current risk: <span className="font-bold text-pg-warn">{(outageProbability * 100).toFixed(0)}%</span>
          </span>
        )}
      </div>
      {chartData.length === 0 ? (
        <p className="py-12 text-center text-gray-500">No forecast data yet</p>
      ) : (
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
            <XAxis dataKey="time" stroke="#6b7280" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
            <YAxis stroke="#ef4444" tick={{ fontSize: 11 }} unit="%" />
            <Tooltip
              contentStyle={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8 }}
            />
            <Area type="monotone" dataKey="risk" stroke="#ef4444" fill="#ef4444" fillOpacity={0.15} name="Outage Risk %" />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
