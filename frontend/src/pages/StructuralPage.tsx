import { useState } from "react";
import { AlertTriangle, Box, ShieldCheck } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import type {
  BlockClassification,
  MissionResponse,
  ShoringResponse,
  StructureAnalysisResponse,
} from "../services/types";

interface StructuralPageProps {
  mission: MissionResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
}

export function StructuralPage({
  mission,
  structure,
  shoring,
}: StructuralPageProps) {
  const [filter, setFilter] = useState<"ALL" | BlockClassification>("ALL");

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to inspect Structural Analysis data.
      </div>
    );
  }

  if (!structure) {
    return (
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
          Note: The Three.js 3D Rubble Viewer (`VIS-01..04`) will be added in Milestone 5, and live PC 3 connection in Milestone 6.
        </p>
      </section>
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
              Shoring & Factor of Safety
            </h3>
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
