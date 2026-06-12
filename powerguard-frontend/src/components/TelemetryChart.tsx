import {
  CartesianGrid, Legend, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { Telemetry } from "../types";

interface Props {
  data: Telemetry[];
}

export default function TelemetryChart({ data }: Props) {
  const chartData = data.map((d) => ({
    time: new Date(d.timestamp).toLocaleTimeString(),
    voltage: d.voltage,
    current: d.current,
    temperature: d.temperature,
  }));

  return (
    <div className="rounded-xl border border-pg-border bg-pg-card p-5">
      <h2 className="mb-4 text-lg font-semibold">Live Telemetry History</h2>
      {chartData.length === 0 ? (
        <p className="py-12 text-center text-gray-500">Waiting for sensor data...</p>
      ) : (
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
            <XAxis dataKey="time" stroke="#6b7280" tick={{ fontSize: 11 }} />
            <YAxis yAxisId="left" stroke="#06b6d4" tick={{ fontSize: 11 }} />
            <YAxis yAxisId="right" orientation="right" stroke="#f59e0b" tick={{ fontSize: 11 }} />
            <Tooltip
              contentStyle={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 8 }}
              labelStyle={{ color: "#9ca3af" }}
            />
            <Legend />
            <Line yAxisId="left" type="monotone" dataKey="voltage" stroke="#06b6d4" dot={false} strokeWidth={2} name="Voltage (V)" />
            <Line yAxisId="right" type="monotone" dataKey="current" stroke="#f59e0b" dot={false} strokeWidth={2} name="Current (A)" />
            <Line yAxisId="left" type="monotone" dataKey="temperature" stroke="#10b981" dot={false} strokeWidth={2} name="Temp (°C)" />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
