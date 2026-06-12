import type { SystemLog } from "../types";

interface Props {
  alerts: SystemLog[];
}

const severityStyle: Record<string, string> = {
  CRITICAL: "border-l-pg-crit bg-pg-crit/5",
  WARNING: "border-l-pg-warn bg-pg-warn/5",
};

export default function AlertsPanel({ alerts }: Props) {
  return (
    <div className="rounded-xl border border-pg-border bg-pg-card p-5">
      <h2 className="mb-4 text-lg font-semibold">التنبيهات — Alerts</h2>
      <div className="max-h-80 space-y-3 overflow-y-auto">
        {alerts.length === 0 ? (
          <p className="py-8 text-center text-gray-500">No alerts — النظام يعمل بشكل طبيعي</p>
        ) : (
          alerts.map((a) => (
            <div
              key={`${a.id}-${a.timestamp}`}
              className={`rounded-lg border-l-4 p-3 ${severityStyle[a.severity] || ""}`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium uppercase text-gray-400">{a.event_type.replace(/_/g, " ")}</span>
                <span className={`text-xs font-bold ${a.severity === "CRITICAL" ? "text-pg-crit" : "text-pg-warn"}`}>
                  {a.severity}
                </span>
              </div>
              <p className="mt-2 font-arabic text-right text-sm leading-relaxed" dir="rtl">
                {a.description_ar}
              </p>
              <div className="mt-1 flex items-center justify-between text-xs text-gray-500">
                <span>{new Date(a.timestamp).toLocaleString()}</span>
                {a.relay_triggered && <span className="text-pg-accent">⚡ Relay triggered</span>}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
