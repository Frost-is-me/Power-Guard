import { useState } from "react";
import type { RelayChannel } from "../types";

interface Props {
  states: Record<number, boolean>;
  onToggle: (channels: RelayChannel[]) => Promise<void>;
}

const CHANNEL_LABELS: Record<number, string> = {
  1: "Backup Power",
  2: "Main Load",
  3: "Auxiliary",
  4: "Spare",
};

export default function RelayControl({ states, onToggle }: Props) {
  const [loading, setLoading] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function toggle(channel: number) {
    setLoading(channel);
    setError("");
    try {
      const newState = !states[channel];
      await onToggle([{ channel, state: newState }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to toggle relay");
    } finally {
      setLoading(null);
    }
  }

  return (
    <div className="rounded-xl border border-pg-border bg-pg-card p-5">
      <h2 className="mb-4 text-lg font-semibold">4-Channel Relay Control</h2>
      {error && <p className="mb-3 rounded bg-pg-crit/10 px-3 py-2 text-sm text-pg-crit">{error}</p>}
      <div className="grid grid-cols-2 gap-3">
        {[1, 2, 3, 4].map((ch) => (
          <button
            key={ch}
            onClick={() => toggle(ch)}
            disabled={loading === ch}
            className={`rounded-lg border p-4 text-left transition-all ${
              states[ch]
                ? "border-pg-ok/50 bg-pg-ok/10"
                : "border-pg-border bg-pg-bg hover:border-pg-accent/40"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-400">CH {ch}</span>
              <span className={`h-3 w-3 rounded-full ${states[ch] ? "bg-pg-ok shadow-[0_0_8px_#10b981]" : "bg-gray-600"}`} />
            </div>
            <p className="mt-1 font-medium">{CHANNEL_LABELS[ch]}</p>
            <p className="mt-1 text-xs text-gray-500">
              {loading === ch ? "Sending..." : states[ch] ? "ON" : "OFF"}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}
