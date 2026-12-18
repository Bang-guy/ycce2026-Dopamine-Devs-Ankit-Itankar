import { useEffect, useState } from "react";
import { Compass, Route as RouteIcon } from "lucide-react";

import { RescueScene3D } from "../3d-viewer/RescueScene3D";
import { StatusBadge } from "../components/StatusBadge";
import type {
  DetectionResultResponse,
  MissionResponse,
  Point3D,
  RemovalPlanResponse,
  RoutePlanResponse,
  ShoringResponse,
  StructureAnalysisResponse,
} from "../services/types";

interface PlanningPageProps {
  mission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  removalPlan: RemovalPlanResponse | null;
  routes: RoutePlanResponse | null;
  routeError: string | null;
  onPlanRoute: (target: Point3D, entryHoleId?: string, clearanceM?: number) => Promise<void>;
  onComputeRemovalPlan: (propCapacityKn?: number) => Promise<void>;
}

export function PlanningPage({
  mission,
  detection,
  structure,
  shoring,
  removalPlan,
  routes,
  routeError,
  onPlanRoute,
  onComputeRemovalPlan,
}: PlanningPageProps) {
  const defaultTarget = detection?.coordinates ?? { x: 2.5, y: 2.5, z: -2.0 };
  const [targetX, setTargetX] = useState(String(defaultTarget.x));
  const [targetY, setTargetY] = useState(String(defaultTarget.y));
  const [targetZ, setTargetZ] = useState(String(defaultTarget.z));
  const [entryHoleId, setEntryHoleId] = useState(
    structure?.entry_holes[0]?.hole_id ?? ""
  );
  const [clearanceM, setClearanceM] = useState("0.5");
  const [planning, setPlanning] = useState(false);
  const [planningRemoval, setPlanningRemoval] = useState(false);

  useEffect(() => {
    const coords = detection?.coordinates ?? { x: 2.5, y: 2.5, z: -2.0 };
    setTargetX(String(coords.x));
    setTargetY(String(coords.y));
    setTargetZ(String(coords.z));
  }, [mission?.mission_id, detection]);

  useEffect(() => {
    setEntryHoleId(structure?.entry_holes[0]?.hole_id ?? "");
  }, [mission?.mission_id, structure]);

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to compute safe rescue paths.
      </div>
    );
  }

  const handlePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    setPlanning(true);
    try {
      await onPlanRoute(
        {
          x: Number(targetX),
          y: Number(targetY),
          z: Number(targetZ),
        },
        entryHoleId || undefined,
        Number(clearanceM) || 0.5
      );
    } finally {
      setPlanning(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-3">
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
        <div className="flex items-center gap-2">
          <Compass className="h-5 w-5 text-sky-400" />
          <h2 className="text-base font-semibold text-slate-100">
            3D Safe Route Planner (PC 1)
          </h2>
        </div>

        <p className="text-xs text-slate-400 leading-relaxed">
          Computes a 3D grid A* path avoiding persisted <strong className="text-red-300">RED</strong> structural blocks. If structural geometry is missing or incomplete, the route is explicitly marked <strong className="text-amber-300">UNCERTAIN</strong>.
        </p>

        <form onSubmit={(e) => void handlePlan(e)} className="space-y-3">
          {structure && structure.entry_holes.length > 0 && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Entry Hole
              </label>
              <select
                value={entryHoleId}
                onChange={(e) => setEntryHoleId(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
              >
                {structure.entry_holes.map((h) => (
                  <option key={h.hole_id} value={h.hole_id}>
                    {h.hole_id} ({h.position.x}, {h.position.y}, {h.position.z}) m
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Target X (m)</label>
              <input
                type="number"
                step="0.1"
                required
                value={targetX}
                onChange={(e) => setTargetX(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Target Y (m)</label>
              <input
                type="number"
                step="0.1"
                required
                value={targetY}
                onChange={(e) => setTargetY(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Target Z (m)</label>
              <input
                type="number"
                step="0.1"
                required
                value={targetZ}
                onChange={(e) => setTargetZ(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Safety Clearance Margin (m)
            </label>
            <input
              type="number"
              step="0.1"
              min="0.1"
              max="3.0"
              value={clearanceM}
              onChange={(e) => setClearanceM(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-slate-100"
            />
          </div>

          <button
            type="submit"
            disabled={planning}
            className="w-full rounded bg-sky-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-500 disabled:opacity-50"
          >
            {planning ? "Computing 3D A* Route..." : "Compute Candidate Route"}
          </button>
        </form>

        {routeError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {routeError}
          </div>
        )}
      </section>

      <section className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <RouteIcon className="h-5 w-5 text-sky-400" />
            <h3 className="text-base font-semibold text-slate-100">
              Candidate Extraction Paths — {mission.mission_id}
            </h3>
          </div>
          {!routes && <StatusBadge tone="AMBER" label="NO ROUTE PLANNED" />}
        </div>

        {routes && routes.warnings.length > 0 && (
          <div className="rounded border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200 space-y-1">
            {routes.warnings.map((w, idx) => (
              <div key={idx}>{w}</div>
            ))}
          </div>
        )}

        {routes && routes.routes.length > 0 ? (
          <div className="space-y-3">
            {routes.routes.map((r) => (
              <div
                key={r.route_id}
                className="rounded-lg border border-slate-800 bg-slate-950/70 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-sm font-bold text-sky-300">
                    {r.route_id} (Entry: {r.entry_hole_id})
                  </span>
                  <div className="flex flex-wrap gap-2">
                    <StatusBadge
                      tone={
                        r.risk_level === "LOW"
                          ? "GREEN"
                          : r.risk_level === "HIGH"
                            ? "RED"
                            : "AMBER"
                      }
                      label={`RISK: ${r.risk_level}`}
                    />
                    {r.shoring_required && (
                      <StatusBadge tone="RED" label="SHORING REQUIRED" />
                    )}
                  </div>
                </div>

                <div className="grid gap-2 sm:grid-cols-3 text-xs text-slate-300">
                  <div>
                    <span className="text-slate-400">Path Length: </span>
                    <span className="font-mono font-semibold">{r.total_length_m} m</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Waypoints: </span>
                    <span className="font-mono font-semibold">{r.waypoints.length}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Avoided RED: </span>
                    <span className="font-mono font-semibold">
                      {r.avoided_red_blocks.length > 0
                        ? r.avoided_red_blocks.join(", ")
                        : "None"}
                    </span>
                  </div>
                </div>

                <div className="max-h-40 overflow-y-auto rounded border border-slate-800 bg-slate-900/70 p-2.5 font-mono text-[11px] text-slate-300">
                  {r.waypoints
                    .map((wp, i) => `#${i + 1} (${wp.x}, ${wp.y}, ${wp.z})`)
                    .join("  ->  ")}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="rounded-lg border border-dashed border-slate-700 bg-slate-950/50 p-6 text-center text-sm text-slate-400">
            Submit target coordinates to generate and persist a candidate 3D rescue path.
          </div>
        )}
      </section>
      </div>

      <RescueScene3D
        detection={detection}
        structure={structure}
        shoring={shoring}
        routes={routes}
      />

      {/* Stage 6 Sequential Removal Order & Per-Step OpenSeesPy Stability Re-Check */}
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-slate-100">
              Stage 6: Computed Block Removal Sequence & Stability Re-Check
            </h3>
            <p className="text-xs text-slate-400">
              Re-runs OpenSeesPy structural equilibrium & FoS (200 kg rescuer load) after EACH block removal. Advisory estimate only.
            </p>
          </div>
          <button
            type="button"
            disabled={planningRemoval || !structure}
            onClick={() => {
              setPlanningRemoval(true);
              void onComputeRemovalPlan(60).finally(() => setPlanningRemoval(false));
            }}
            className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
          >
            {planningRemoval ? "Simulating..." : "Compute Removal Order"}
          </button>
        </div>

        {removalPlan ? (
          <div className="space-y-3">
            <div className="flex flex-wrap gap-3 text-xs text-slate-300">
              <span>
                <strong>Recommended Order:</strong>{" "}
                <code className="text-sky-300">
                  {removalPlan.recommended_removal_order.length > 0
                    ? removalPlan.recommended_removal_order.join(" -> ")
                    : "None safely removable"}
                </code>
              </span>
              <span>
                <strong>FoS Before:</strong> {removalPlan.fos_before ?? "N/A"} |{" "}
                <strong>FoS After:</strong> {removalPlan.fos_after ?? "N/A"}
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400 uppercase">
                  <tr>
                    <th className="py-2 pr-3">Step</th>
                    <th className="py-2 pr-3">Block</th>
                    <th className="py-2 pr-3">Re-Check</th>
                    <th className="py-2 pr-3">Max Disp. After</th>
                    <th className="py-2 pr-3">FoS Before → After</th>
                    <th className="py-2">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {removalPlan.steps.map((s) => (
                    <tr key={`${s.step}-${s.removed_block_id}`} className="text-slate-200">
                      <td className="py-2 pr-3 font-mono">#{s.step}</td>
                      <td className="py-2 pr-3 font-mono font-bold text-sky-300">
                        {s.removed_block_id}
                      </td>
                      <td className="py-2 pr-3">
                        <StatusBadge
                          tone={s.stable ? "GREEN" : "RED"}
                          label={s.status}
                        />
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {s.max_displacement_after_cm !== null
                          ? `${s.max_displacement_after_cm.toFixed(2)} cm`
                          : "N/A"}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {s.fos_before_step ?? "N/A"} → {s.fos_after_step ?? "N/A"}
                      </td>
                      <td className="py-2 text-slate-400">{s.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <p className="text-xs text-slate-400">
            Run Stage 2 Structural Pre-Check first, then click <strong>Compute Removal Order</strong> to simulate step-by-step debris removal stability.
          </p>
        )}
      </section>
    </div>
  );
}
