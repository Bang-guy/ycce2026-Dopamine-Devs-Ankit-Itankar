import { useEffect, useRef, useState } from "react";

export type SyncState = "connecting" | "connected" | "disconnected";

export interface SyncEvent {
  event: string;
  mission_id?: string;
  timestamp?: string;
  payload?: Record<string, unknown>;
}

/**
 * Connects to PC 1 WebSocket (/api/sync) using the current page host so mobile LAN
 * browsers automatically resolve PC 1's IP without hardcoded localhost URLs.
 */
export function useMissionSync(
  missionId: string | null,
  onEvent?: (evt: SyncEvent) => void
): SyncState {
  const [syncState, setSyncState] = useState<SyncState>("disconnected");
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!missionId) {
      setSyncState("disconnected");
      return;
    }

    let cancelled = false;
    let socket: WebSocket | null = null;
    let retryTimer: number | null = null;
    let attempt = 0;

    const connect = () => {
      if (cancelled) return;
      setSyncState("connecting");

      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const url = `${proto}//${window.location.host}/api/sync?mission_id=${encodeURIComponent(missionId)}`;

      try {
        socket = new WebSocket(url);
      } catch {
        setSyncState("disconnected");
        return;
      }

      socket.onopen = () => {
        if (cancelled) return;
        attempt = 0;
        setSyncState("connected");
      };

      socket.onmessage = (msg) => {
        if (cancelled) return;
        try {
          const parsed = JSON.parse(String(msg.data)) as SyncEvent;
          onEventRef.current?.(parsed);
        } catch {
          // Ignore malformed event frame
        }
      };

      socket.onclose = () => {
        if (cancelled) return;
        setSyncState("disconnected");
        const delayMs = Math.min(15000, 2000 * Math.pow(1.5, attempt));
        attempt += 1;
        retryTimer = window.setTimeout(connect, delayMs);
      };

      socket.onerror = () => {
        socket?.close();
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (retryTimer !== null) window.clearTimeout(retryTimer);
      socket?.close();
    };
  }, [missionId]);

  return syncState;
}
