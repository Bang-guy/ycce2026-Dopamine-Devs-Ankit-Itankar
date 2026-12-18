import { RefreshCw, ServerCrash, Wifi } from "lucide-react";

import type { HealthResponse } from "../services/types";
import type { SyncState } from "../services/ws";
import { StatusBadge } from "./StatusBadge";

interface ConnectionBannerProps {
  health: HealthResponse | null;
  error: string | null;
  loading: boolean;
  syncState: SyncState;
  onRefresh: () => void;
}

export function ConnectionBanner({
  health,
  error,
  loading,
  syncState,
  onRefresh,
}: ConnectionBannerProps) {
  const pc1Online = health !== null && error === null;
  const pc2 = health?.engines.life_detection;
  const pc3 = health?.engines.structural;

  return (
    <div
      className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border px-4 py-2.5 text-xs ${
        pc1Online
          ? "border-slate-800 bg-slate-900/90 text-slate-200"
          : "border-red-500/60 bg-red-950/60 text-red-100"
      }`}
      role="status"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 font-semibold">
          {pc1Online ? (
            <Wifi className="h-4 w-4 text-sky-400" />
          ) : (
            <ServerCrash className="h-4 w-4 text-red-400" />
          )}
          <span>PC 1 CENTRAL OS:</span>
          {pc1Online ? (
            <StatusBadge tone="GREEN" label="ONLINE (LAN)" />
          ) : (
            <StatusBadge tone="RED" label="DISCONNECTED" pulse />
          )}
        </div>

        {pc1Online && (
          <>
            <div className="flex items-center gap-1.5">
              <span className="text-slate-400">SQLite:</span>
              <StatusBadge
                tone={health.database.connected ? "GREEN" : "RED"}
                label={health.database.connected ? "READY" : "ERROR"}
              />
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-slate-400">PC 2 (Life):</span>
              <StatusBadge
                tone={
                  pc2?.mode === "not_integrated" || pc2?.mode === "mock"
                    ? "AMBER"
                    : pc2?.reachable
                      ? "GREEN"
                      : "RED"
                }
                label={
                  pc2?.mode === "not_integrated"
                    ? "NOT INTEGRATED"
                    : pc2?.mode === "mock"
                      ? "STANDBY (NO LIVE PC2)"
                      : pc2?.mode === "local"
                        ? pc2.reachable
                          ? "LOCAL (:8001)"
                          : "LOCAL OFFLINE"
                        : pc2?.reachable
                          ? "CONNECTED"
                          : "OFFLINE"
                }
              />
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-slate-400">Structural (PC 3):</span>
              <StatusBadge
                tone={
                  pc3?.mode === "mock"
                    ? "AMBER"
                    : pc3?.reachable
                      ? "GREEN"
                      : "RED"
                }
                label={
                  pc3?.mode === "mock"
                    ? "STANDBY"
                    : pc3?.mode === "local"
                      ? pc3.reachable
                        ? "LOCAL (:8002)"
                        : "LOCAL OFFLINE"
                      : pc3?.reachable
                        ? "CONNECTED"
                        : "OFFLINE"
                }
              />
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-slate-400">LAN Sync:</span>
              <StatusBadge
                tone={
                  syncState === "connected"
                    ? "GREEN"
                    : syncState === "connecting"
                      ? "BLUE"
                      : "AMBER"
                }
                label={syncState.toUpperCase()}
              />
            </div>
          </>
        )}

        {error && <span className="text-red-200">{error}</span>}
      </div>

      <button
        type="button"
        onClick={onRefresh}
        disabled={loading}
        className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-700 disabled:opacity-50"
      >
        <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
        Refresh Status
      </button>
    </div>
  );
}
