import { useState } from "react";
import { AlertTriangle, Flame, Plus } from "lucide-react";

import { ArtifactUploadPanel } from "../components/ArtifactUploadPanel";
import { StatusBadge } from "../components/StatusBadge";
import type {
  MissionResponse,
  TriageAnalyzeResponse,
  UploadedArtifactResponse,
  ZoneInput,
} from "../services/types";

interface TriagePageProps {
  mission: MissionResponse | null;
  triage: TriageAnalyzeResponse | null;
  artifacts: UploadedArtifactResponse[];
  triageError: string | null;
  onRunTriage: (zones: ZoneInput[], artifactId?: number) => Promise<void>;
  onRefreshArtifacts: () => Promise<void>;
}

const DEFAULT_ZONES: ZoneInput[] = [
  {
    zone_id: "ZONE_A",
    label: "North Stairwell & Lean-To",
    features: ["stairwell", "lean_to_slab", "void"],
    floors_above: 3,
    accessibility: "moderate",
    row: 0,
    col: 0,
  },
  {
    zone_id: "ZONE_B",
    label: "Central Elevator / Core",
    features: ["building_core", "void"],
    floors_above: 4,
    accessibility: "difficult",
    row: 0,
    col: 1,
  },
  {
    zone_id: "ZONE_C",
    label: "South Pancake Bay",
    features: ["pancake_collapse"],
    floors_above: 2,
    accessibility: "moderate",
    row: 1,
    col: 0,
  },
  {
    zone_id: "ZONE_D",
    label: "West Perimeter Ramp",
    features: ["basement"],
    floors_above: 1,
    accessibility: "easy",
    row: 1,
    col: 1,
  },
];

function heatTileClass(tier: "HIGH" | "MEDIUM" | "LOW"): string {
  if (tier === "HIGH") return "border-red-500/60 bg-red-950/50 text-red-100";
  if (tier === "MEDIUM") return "border-amber-500/60 bg-amber-950/50 text-amber-100";
  return "border-sky-500/40 bg-slate-950/70 text-slate-200";
}

export function TriagePage({
  mission,
  triage,
  artifacts,
  triageError,
  onRunTriage,
  onRefreshArtifacts,
}: TriagePageProps) {
  const [zones, setZones] = useState<ZoneInput[]>(DEFAULT_ZONES);
  const [selectedArtifactId, setSelectedArtifactId] = useState<string>("");
  const [running, setRunning] = useState(false);

  const [newZoneId, setNewZoneId] = useState("ZONE_E");
  const [newZoneLabel, setNewZoneLabel] = useState("East Annex Core");
  const [newFeature, setNewFeature] = useState("void");

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to run Stage 1 Macro Triage.
      </div>
    );
  }

  const sitemapArtifacts = artifacts.filter((a) => a.artifact_type === "sitemap");

  const handleRun = () => {
    setRunning(true);
    const artId = selectedArtifactId ? Number(selectedArtifactId) : undefined;
    void onRunTriage(zones, artId).finally(() => setRunning(false));
  };

  const handleAddZone = () => {
    const id = newZoneId.trim().toUpperCase();
    if (!id || zones.some((z) => z.zone_id === id)) return;
    const idx = zones.length;
    setZones((prev) => [
      ...prev,
      {
        zone_id: id,
        label: newZoneLabel.trim() || id,
        features: [newFeature],
        floors_above: 2,
        accessibility: "moderate",
        row: Math.floor(idx / 2),
        col: idx % 2,
      },
    ]);
  };

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/50 bg-amber-950/30 p-3 text-xs text-amber-200">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-400" />
        <div>
          <strong>STAGE 1 HEURISTIC NOTICE:</strong> Macro Triage scores structural void likelihood (voids, lean-to slabs, stairwells, cores) for sensor deployment ordering ONLY. It is <strong>NOT a life detector</strong> and must never be presented as &ldquo;people are here&rdquo;.
        </div>
      </div>

      <ArtifactUploadPanel
        missionId={mission.mission_id}
        artifactType="sitemap"
        title="Stage 1 Site Maps & Drone Imagery (.png, .jpg, .json, .geojson)"
        accept=".png,.jpg,.jpeg,.webp,.json,.geojson"
        artifacts={artifacts}
        onUploaded={onRefreshArtifacts}
      />

      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Flame className="h-5 w-5 text-amber-400" />
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Burial-Zone Priority Triage — {mission.mission_id}
              </h2>
              <p className="text-xs text-slate-400">
                Rule-based structural zone scoring ({zones.length} candidate zones configured)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {sitemapArtifacts.length > 0 && (
              <select
                value={selectedArtifactId}
                onChange={(e) => setSelectedArtifactId(e.target.value)}
                aria-label="Site map artifact"
                className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
              >
                <option value="">Zone form input</option>
                {sitemapArtifacts.map((a) => (
                  <option key={a.id} value={String(a.id)}>
                    Map: {a.filename} (#{a.id})
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              disabled={running}
              onClick={handleRun}
              className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
            >
              {running ? "Scoring..." : "Compute Triage Heatmap"}
            </button>
          </div>
        </div>

        {triageError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {triageError}
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2 rounded border border-slate-800 bg-slate-950/60 p-2.5 text-xs">
          <input
            type="text"
            value={newZoneId}
            onChange={(e) => setNewZoneId(e.target.value)}
            placeholder="ZONE_ID"
            className="w-24 rounded border border-slate-700 bg-slate-950 px-2 py-1 font-mono text-slate-100"
          />
          <input
            type="text"
            value={newZoneLabel}
            onChange={(e) => setNewZoneLabel(e.target.value)}
            placeholder="Zone label"
            className="flex-1 min-w-[140px] rounded border border-slate-700 bg-slate-950 px-2 py-1 text-slate-100"
          />
          <select
            value={newFeature}
            onChange={(e) => setNewFeature(e.target.value)}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-slate-100"
          >
            <option value="void">void</option>
            <option value="stairwell">stairwell</option>
            <option value="lean_to_slab">lean_to_slab</option>
            <option value="building_core">building_core</option>
            <option value="pancake_collapse">pancake_collapse</option>
            <option value="basement">basement</option>
          </select>
          <button
            type="button"
            onClick={handleAddZone}
            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-2.5 py-1 font-semibold text-slate-200 hover:bg-slate-700"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Zone
          </button>
        </div>

        {triage && triage.zones.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {triage.zones.map((z) => (
              <div
                key={z.zone_id}
                className={`rounded-lg border p-4 space-y-2 ${heatTileClass(z.priority_tier)}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-sm font-bold">{z.zone_id}</span>
                    <span className="ml-2 text-xs opacity-90">{z.label}</span>
                  </div>
                  <StatusBadge
                    tone={
                      z.priority_tier === "HIGH"
                        ? "RED"
                        : z.priority_tier === "MEDIUM"
                          ? "AMBER"
                          : "BLUE"
                    }
                    label={`${z.priority_score.toFixed(1)} (${z.priority_tier})`}
                  />
                </div>
                <ul className="list-disc pl-4 text-xs opacity-90 space-y-0.5">
                  {z.reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        ) : (
          <div className="rounded border border-dashed border-slate-700 bg-slate-950/50 p-6 text-center text-xs text-slate-400">
            Click <strong>Compute Triage Heatmap</strong> to rank zones for Stage 2 Structural Pre-Check & Stage 3 sensor survey.
          </div>
        )}
      </section>
    </div>
  );
}
