import { useState } from "react";
import { AlertTriangle, Box, ShieldCheck } from "lucide-react";

import { RescueScene3D } from "../3d-viewer/RescueScene3D";
import { ArtifactUploadPanel } from "../components/ArtifactUploadPanel";
import { StatusBadge } from "../components/StatusBadge";
import type {
  BlockClassification,
  DetectionResultResponse,
  MissionResponse,
  RoutePlanResponse,
  ShoringResponse,
  StructureAnalysisResponse,
  UploadedArtifactResponse,
} from "../services/types";

interface StructuralPageProps {
  mission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  routes: RoutePlanResponse | null;
  artifacts: UploadedArtifactResponse[];
  structureError: string | null;
  onRunStructureAnalysis: (sceneId: string) => Promise<void>;
  onEvaluateShoring: (blockId: string, capacityKn: number) => Promise<void>;
  onRefreshArtifacts: () => Promise<void>;
}

export function StructuralPage({
  mission,
  detection,
  structure,
  shoring,
  routes,
  artifacts,
  structureError,
  onRunStructureAnalysis,
  onEvaluateShoring,
  onRefreshArtifacts,
}: StructuralPageProps) {
  const [filter, setFilter] = useState<"ALL" | BlockClassification>("ALL");
  const [sceneId, setSceneId] = useState("synthetic_rubble_01");
  const [analyzing, setAnalyzing] = useState(false);
  const [shoringCapKn, setShoringCapKn] = useState("60");
  const [shoringBusy, setShoringBusy] = useState(false);

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to inspect Structural Analysis data.
      </div>
    );
  }

  if (!structure) {
    return (
      <div className="space-y-4">
        <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              PC 3 Structural Intelligence Trigger (LAN :8002)
            </h2>
            <p className="text-xs text-slate-400">
              Requires PC 3 running on port 8002 with PC3_MODE=remote on PC 1.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={sceneId}
              onChange={(e) => setSceneId(e.target.value)}
              placeholder="synthetic_rubble_01"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
            />
            <button
              type="button"
              disabled={analyzing || !sceneId.trim()}
              onClick={() => {
                setAnalyzing(true);
                void onRunStructureAnalysis(sceneId.trim()).finally(() =>
                  setAnalyzing(false)
                );
              }}
              className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {analyzing ? "Querying PC 3..." : "Run PC 3 Analysis"}
            </button>
          </div>
        </section>

        {structureError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {structureError}
          </div>
        )}

        <ArtifactUploadPanel
          missionId={mission.mission_id}
          artifactType="rubble"
          title="3D Rubble Scene Files (PC 3 Input)"
          accept=".json,.obj,.ply,.stl,.glb"
          artifacts={artifacts}
          onUploaded={onRefreshArtifacts}
        />

        <section className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-400" />
              <h2 className="text-base font-semibold text-slate-100">
                Structural Intelligence — {mission.mission_id}
              </h2>
            </div>
            <StatusBadge tone="AMBER" label="NO PC 3 DATA RECORDED" />
          </div>
          <p className="text-sm text-slate-300">
            No structural model, keystone classifications, or Factor of Safety calculations from <strong>PC 3 (Structural Intelligence Engine)</strong> are stored for this mission yet.
          </p>
          <p className="text-xs text-slate-400">
            The 3D viewport below displays any persisted detection coordinates or planned routes on the 16x16 m datum until PC 3 connects in Milestone 6.
          </p>
        </section>

        <RescueScene3D
          detection={detection}
          structure={null}
          shoring={shoring}
          routes={routes}
        />
      </div>
    );
  }

  const redCount = structure.blocks.filter((b) => b.classification === "RED").length;
  const amberCount = structure.blocks.filter((b) => b.classification === "AMBER").length;
  const greenCount = structure.blocks.filter((b) => b.classification === "GREEN").length;
  const filteredBlocks =
    filter === "ALL"
      ? structure.blocks
      : structure.blocks.filter((b) => b.classification === filter);

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-100">
            PC 3 Structural Intelligence Trigger (LAN :8002)
          </h2>
          <p className="text-xs text-slate-400">
            Re-run analysis from PC 3 service on port 8002 (never fakes unavailable data).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            value={sceneId}
            onChange={(e) => setSceneId(e.target.value)}
            placeholder="synthetic_rubble_01"
            className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
          />
          <button
            type="button"
            disabled={analyzing || !sceneId.trim()}
            onClick={() => {
              setAnalyzing(true);
              void onRunStructureAnalysis(sceneId.trim()).finally(() =>
                setAnalyzing(false)
              );
            }}
            className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
          >
            {analyzing ? "Querying PC 3..." : "Run PC 3 Analysis"}
          </button>
        </div>
      </section>

      {structureError && (
        <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
          {structureError}
        </div>
      )}

      <ArtifactUploadPanel
        missionId={mission.mission_id}
        artifactType="rubble"
        title="3D Rubble Scene Files (PC 3 Input)"
        accept=".json,.obj,.ply,.stl,.glb"
        artifacts={artifacts}
        onUploaded={onRefreshArtifacts}
      />

      <RescueScene3D
        detection={detection}
        structure={structure}
        shoring={shoring}
        routes={routes}
      />

      {/* KPI & Shoring Summary */}
      <div className="grid gap-4 lg:grid-cols-3">
        <section className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Box className="h-5 w-5 text-sky-400" />
              <h2 className="text-base font-semibold text-slate-100">
                Rubble Block Classifications — {mission.mission_id}
              </h2>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge tone="RED" label={`RED: ${redCount}`} />
              <StatusBadge tone="AMBER" label={`AMBER: ${amberCount}`} />
              <StatusBadge tone="GREEN" label={`GREEN: ${greenCount}`} />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {(["ALL", "RED", "AMBER", "GREEN"] as const).map((tier) => (
              <button
                key={tier}
                type="button"
                onClick={() => setFilter(tier)}
                className={`rounded border px-2.5 py-1 text-xs font-semibold transition ${
                  filter === tier
                    ? "border-sky-500 bg-sky-950/60 text-sky-200"
                    : "border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200"
                }`}
              >
                {tier}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2 pr-3">Block</th>
                  <th className="py-2 pr-3">Tier</th>
                  <th className="py-2 pr-3">Displacement</th>
                  <th className="py-2 pr-3">Keystone</th>
                  <th className="py-2 pr-3">Residual Cap.</th>
                  <th className="py-2">Defects</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {filteredBlocks.map((b) => (
                  <tr key={b.block_id} className="text-slate-200">
                    <td className="py-2.5 pr-3 font-mono font-bold text-sky-300">
                      {b.block_id}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge tone={b.classification} label={b.classification} />
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {b.displacement_cm !== null
                        ? `${b.displacement_cm.toFixed(1)} cm`
                        : "N/A"}
                    </td>
                    <td className="py-2.5 pr-3">
                      {b.keystone ? (
                        <StatusBadge tone="RED" label="KEYSTONE (>5 cm)" />
                      ) : (
                        <span className="text-slate-400">No</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {b.residual_bearing_capacity_kpa !== null
                        ? `${b.residual_bearing_capacity_kpa.toFixed(1)} kPa`
                        : "N/A"}
                    </td>
                    <td className="py-2.5 text-slate-400">
                      {b.defects.length > 0
                        ? b.defects.map((d) => `${d.type} (${d.severity})`).join(", ")
                        : "None reported"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Shoring & Assumptions */}
        <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-sky-400" />
            <h3 className="text-sm font-semibold text-slate-100">
              Shoring & Factor of Safety (200 kg Load)
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="text-xs text-slate-400">Prop Capacity (kN):</label>
            <input
              type="number"
              min="5"
              step="5"
              value={shoringCapKn}
              onChange={(e) => setShoringCapKn(e.target.value)}
              className="w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono text-xs text-slate-100"
            />
            <button
              type="button"
              disabled={shoringBusy || structure.blocks.length === 0}
              onClick={() => {
                const target =
                  structure.blocks.find((b) => b.keystone || b.classification !== "GREEN") ??
                  structure.blocks[0];
                if (!target) return;
                setShoringBusy(true);
                void onEvaluateShoring(
                  target.block_id,
                  Number(shoringCapKn) || 60
                ).finally(() => setShoringBusy(false));
              }}
              className="rounded bg-sky-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {shoringBusy ? "Checking..." : "Evaluate Shoring"}
            </button>
          </div>

          {shoring ? (
            <div className="space-y-2.5 text-xs">
              <div className="rounded border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Factor of Safety:</span>
                  <StatusBadge
                    tone={shoring.meets_target_fos ? "GREEN" : "RED"}
                    label={`${shoring.factor_of_safety.toFixed(2)} (${shoring.meets_target_fos ? ">= 2.0" : "< 2.0"})`}
                  />
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Rescuer Load:</span>
                  <span className="font-mono">{shoring.load_kg} kg</span>
                </div>
                <div className="flex justify-between text-slate-300">
                  <span>Recommended Props:</span>
                  <span className="font-mono">{shoring.locations.length}</span>
                </div>
              </div>
              <p className="text-slate-400">
                <strong>Method:</strong> {shoring.calculation_method}
              </p>
            </div>
          ) : (
            <div className="rounded border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200">
              No shoring / 200 kg FoS simulation recorded from PC 3 yet.
            </div>
          )}

          <div className="border-t border-slate-800 pt-3 text-xs space-y-1.5 text-slate-400">
            <div>
              <strong className="text-slate-300">Method:</strong>{" "}
              {structure.calculation_method}
            </div>
            {structure.assumptions.length > 0 && (
              <div>
                <strong className="text-slate-300">Assumptions:</strong>{" "}
                {structure.assumptions.join("; ")}
              </div>
            )}
            {structure.limitations.length > 0 && (
              <div>
                <strong className="text-slate-300">Limitations:</strong>{" "}
                {structure.limitations.join("; ")}
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
