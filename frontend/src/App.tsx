import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, PlusCircle } from "lucide-react";

import { ConnectionBanner } from "./components/ConnectionBanner";
import { Layout, type NavSection } from "./components/Layout";
import { SafetyDisclaimer } from "./components/SafetyDisclaimer";
import { StatusBadge } from "./components/StatusBadge";
import { ApiError, rescueApi } from "./services/api";
import type { HealthResponse, MissionResponse, RiskTone } from "./services/types";

function statusTone(status: MissionResponse["status"]): RiskTone {
  switch (status) {
    case "ACTIVE":
    case "COMPLETED":
      return "GREEN";
    case "UNDER_ANALYSIS":
    case "RESCUE_PLANNING":
      return "AMBER";
    default:
      return "BLUE";
  }
}

export function App() {
  const [section, setSection] = useState<NavSection>("overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);

  const [missions, setMissions] = useState<MissionResponse[]>([]);
  const [selectedMissionId, setSelectedMissionId] = useState<string | null>(null);
  const [missionError, setMissionError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [location, setLocation] = useState("");
  const [notes, setNotes] = useState("");
  const [creating, setCreating] = useState(false);

  const refreshSystem = useCallback(async () => {
    setHealthLoading(true);
    try {
      const [h, m] = await Promise.all([
        rescueApi.getHealth(),
        rescueApi.listMissions(),
      ]);
      setHealth(h);
      setHealthError(null);
      setMissions(m.missions);
      setMissionError(null);
      setSelectedMissionId((prev) => prev ?? m.missions[0]?.mission_id ?? null);
    } catch (err) {
      const message =
        err instanceof ApiError ? err.message : "Unable to reach PC 1 Central Server.";
      setHealthError(message);
      setHealth(null);
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSystem();
  }, [refreshSystem]);

  const handleCreateMission = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !location.trim()) return;
    setCreating(true);
    setMissionError(null);
    try {
      const created = await rescueApi.createMission({
        title: title.trim(),
        location: location.trim(),
        incident_notes: notes.trim(),
      });
      setTitle("");
      setLocation("");
      setNotes("");
      setMissions((prev) => [created, ...prev]);
      setSelectedMissionId(created.mission_id);
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to create mission."
      );
    } finally {
      setCreating(false);
    }
  };

  const selectedMission =
    missions.find((m) => m.mission_id === selectedMissionId) ?? null;

  return (
    <Layout
      activeSection={section}
      onSelectSection={setSection}
      activeMissionId={selectedMission?.mission_id ?? null}
      topBanner={
        <div className="space-y-3">
          <ConnectionBanner
            health={health}
            error={healthError}
            loading={healthLoading}
            onRefresh={() => void refreshSystem()}
          />
          <SafetyDisclaimer />
        </div>
      }
    >
      {section === "overview" && (
        <div className="grid gap-4 lg:grid-cols-3">
          {/* Mission List & Selection */}
          <section className="lg:col-span-2 rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-100">
                  Mission Control Registry
                </h2>
                <p className="text-xs text-slate-400">
                  SQLite-backed rescue operations (PC 1 Central Server)
                </p>
              </div>
              <StatusBadge tone="BLUE" label={`${missions.length} MISSIONS`} />
            </div>

            {missionError && (
              <div className="rounded border border-red-500/50 bg-red-950/50 px-3 py-2 text-xs text-red-200">
                {missionError}
              </div>
            )}

            {missions.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-700 bg-slate-950/50 p-6 text-center text-sm text-slate-400">
                No missions recorded yet. Create a rescue mission to begin tracking sensor, structural, and routing states.
              </div>
            ) : (
              <div className="space-y-2.5">
                {missions.map((mission) => {
                  const selected = mission.mission_id === selectedMissionId;
                  return (
                    <button
                      key={mission.mission_id}
                      type="button"
                      onClick={() => setSelectedMissionId(mission.mission_id)}
                      className={`w-full rounded-lg border p-3.5 text-left transition ${
                        selected
                          ? "border-sky-500/60 bg-sky-950/30"
                          : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-sky-300">
                            {mission.mission_id}
                          </span>
                          <span className="text-sm font-semibold text-slate-100">
                            {mission.title}
                          </span>
                        </div>
                        <StatusBadge
                          tone={statusTone(mission.status)}
                          label={mission.status}
                        />
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        Location: {mission.location}
                      </p>
                      <div className="mt-2.5 flex flex-wrap gap-2">
                        <StatusBadge
                          tone={mission.has_detection_result ? "BLUE" : "AMBER"}
                          label={
                            mission.has_detection_result
                              ? "LIFE DATA READY"
                              : "NO LIFE DATA"
                          }
                        />
                        <StatusBadge
                          tone={mission.has_structural_result ? "BLUE" : "AMBER"}
                          label={
                            mission.has_structural_result
                              ? "STRUCTURAL DATA READY"
                              : "NO STRUCTURAL DATA"
                          }
                        />
                        <StatusBadge
                          tone={mission.has_route_plan ? "BLUE" : "AMBER"}
                          label={
                            mission.has_route_plan ? "ROUTE PLANNED" : "NO ROUTE"
                          }
                        />
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </section>

          {/* Create Mission Form */}
          <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
            <div className="flex items-center gap-2">
              <PlusCircle className="h-4 w-4 text-sky-400" />
              <h2 className="text-base font-semibold text-slate-100">
                Create Rescue Mission
              </h2>
            </div>

            <form onSubmit={(e) => void handleCreateMission(e)} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Mission Title
                </label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Sector 4 Collapsed Wing"
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Location / Zone
                </label>
                <input
                  type="text"
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="e.g., Block B — North Stairwell"
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Incident Notes
                </label>
                <textarea
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Structural conditions, estimated depth, sensor array notes..."
                  className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
                />
              </div>

              <button
                type="submit"
                disabled={creating || !title.trim() || !location.trim()}
                className="w-full rounded bg-sky-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {creating ? "Creating Mission..." : "Initialize Mission"}
              </button>
            </form>
          </section>
        </div>
      )}

      {section !== "overview" && (
        <section className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 space-y-3">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-400" />
              <h2 className="text-base font-semibold text-slate-100 uppercase tracking-wide">
                {section === "detection" && "Life Detection Console (PC 2 Integration Pending)"}
                {section === "structural" && "Structural Analysis & 3D Viewport (Milestones 4–5)"}
                {section === "planning" && "Rescue Path Planning (Milestones 4–5)"}
                {section === "reports" && "Advisory AI & Evaluation Reports (Milestones 4–8)"}
              </h2>
            </div>
            <StatusBadge tone="AMBER" label="DATA UNAVAILABLE" />
          </div>
          <p className="text-sm text-slate-300 leading-relaxed">
            This module is wired into the PC 1 tactical shell (Milestone 3). No verified engineering outputs exist for{" "}
            <span className="font-mono text-sky-300">
              {selectedMission?.mission_id ?? "the selected mission"}
            </span>{" "}
            yet, and SUB-SURFACE never fabricates coordinates, keystones, or Factor of Safety values.
          </p>
          <p className="text-xs text-slate-400">
            Next steps: Milestone 4 builds the full dashboard panels (`DSH-01..04`) and Milestone 5 builds the Three.js 3D rescue viewer (`VIS-01..04`).
          </p>
        </section>
      )}
    </Layout>
  );
}

export default App;
