import { useEffect, useState } from "react";
import { io, Socket } from "socket.io-client";
import type { SystemLog, Telemetry } from "../types";

export function useSocket() {
  const [connected, setConnected] = useState(false);
  const [liveTelemetry, setLiveTelemetry] = useState<Telemetry | null>(null);
  const [alerts, setAlerts] = useState<SystemLog[]>([]);
  const [relayStates, setRelayStates] = useState<Record<number, boolean>>({
    1: false, 2: false, 3: false, 4: false,
  });

  useEffect(() => {
    const socket: Socket = io(window.location.origin, {
      path: "/socket.io",
      transports: ["websocket", "polling"],
    });

    socket.on("connect", () => setConnected(true));
    socket.on("disconnect", () => setConnected(false));

    socket.on("connection_ack", () => setConnected(true));

    socket.on("live_telemetry", (data: Telemetry) => {
      setLiveTelemetry(data);
    });

    socket.on("system_alert", (data: SystemLog) => {
      setAlerts((prev) => [data, ...prev].slice(0, 30));
    });

    socket.on("relay_state", (data: { channels: Record<string, boolean> }) => {
      const mapped: Record<number, boolean> = { 1: false, 2: false, 3: false, 4: false };
      for (const [ch, state] of Object.entries(data.channels)) {
        mapped[Number(ch)] = state;
      }
      setRelayStates(mapped);
    });

    return () => { socket.disconnect(); };
  }, []);

  return { connected, liveTelemetry, alerts, relayStates, setRelayStates };
}
