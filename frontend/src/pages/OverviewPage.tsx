import { useEffect, useState } from "react";
import { Laptop, Pencil, PlusCircle, Trash2 } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import type {
  DetectionResultResponse,
  DeviceRegistration,
  MissionCreate,
  MissionResponse,
  MissionStatus,
  MissionUpdate,
  RiskTone,
  ShoringResponse,
  StructureAnalysisResponse,
} from "../services/types";

const MISSION_STATUSES: MissionStatus[] = [
  "CREATED",
  "ACTIVE",
  "UNDER_ANALYSIS",
  "RESCUE_PLANNING",
  "COMPLETED",
  "ARCHIVED",
];

function statusTone(status: MissionStatus): RiskTone {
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

interface OverviewPageProps {
  missions: MissionResponse[];
  selectedMission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  missionError: string | null;
  onSelectMission: (missionId: string) => void;
  onCreateMission: (payload: MissionCreate) => Promise<void>;
  onUpdateMission: (missionId: string, payload: MissionUpdate) => Promise<void>;
  onDeleteMission: (missionId: string) => Promise<void>;
  onRegisterDevice: (missionId: string, payload: DeviceRegistration) => Promise<void>;
}

export function OverviewPage({
  missions,
  selectedMission,
  detection,
  structure,
  shoring,
  missionError,
  onSelectMission,
  onCreateMission,
  onUpdateMission,
  onDeleteMission,
  onRegisterDevice,
}: OverviewPageProps) {
  const [title, setTitle] = useState("");
  const [location, setLocation] = useState("");
  const [notes, setNotes] = useState("");
  const [creating, setCreating] = useState(false);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  // Inline mission metadata editor state
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editLocation, setEditLocation] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  // LAN device registration state
  const [deviceName, setDeviceName] = useState("Field Rescue Tablet");
  const [platform, setPlatform] = useState("android-mobile");
  const [registeringDevice, setRegisteringDevice] = useState(false);

  useEffect(() => {
    setEditing(false);
    if (selectedMission) {
      setEditTitle(selectedMission.title);
      setEditLocation(selectedMission.location);
      setEditNotes(selectedMission.incident_notes);
    }
  }, [selectedMission]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !location.trim()) return;
    setCreating(true);
    try {
      await onCreateMission({
        title: title.trim(),
        location: location.trim(),
        incident_notes: notes.trim(),
      });
      setTitle("");
      setLocation("");
      setNotes("");
    } finally {
      setCreating(false);
    }
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMission || !editTitle.trim() || !editLocation.trim()) return;
    setSavingEdit(true);
    try {
      await onUpdateMission(selectedMission.mission_id, {
        title: editTitle.trim(),
        location: editLocation.trim(),
        incident_notes: editNotes.trim(),
      });
      setEditing(false);
    } finally {
      setSavingEdit(false);
    }
  };

  const handleRegisterDevice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMission || !deviceName.trim()) return;
    setRegisteringDevice(true);
    try {
      const storageKey = "subsurface_device_id";
      let deviceId = window.localStorage.getItem(storageKey);
      if (!deviceId) {
        deviceId = `dev-${Math.random().toString(36).slice(2, 8)}`;
        window.localStorage.setItem(storageKey, deviceId);
      }
      await onRegisterDevice(selectedMission.mission_id, {
        device_id: deviceId,
        device_name: deviceName.trim(),
        platform,
      });
    } finally {
      setRegisteringDevice(false);
    }
  };

  const redKeystones =
    structure?.blocks.filter((b) => b.classification === "RED" || b.keystone) ?? [];

  return (
    <div className="space-y-4">
      {/* Active Mission Tactical Summary Strip */}
      {selectedMission && (
        <section className="rounded-lg border border-slate-800 bg-slate-900/80 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-bold text-sky-300">
                  {selectedMission.mission_id}
                </span>
                <h2 className="text-lg font-bold text-slate-100">
                  {selectedMission.title}
                </h2>
                <button
                  type="button"
                  onClick={() => setEditing((v) => !v)}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300 hover:bg-slate-700"
                >
                  <Pencil className="h-3 w-3" />
                  {editing ? "Cancel" : "Edit Details"}
                </button>
              </div>
              <p className="text-xs text-slate-400">
                Location: {selectedMission.location}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <label className="text-xs text-slate-400" htmlFor="mission-status-select">
                Status:
              </label>
              <select
                id="mission-status-select"
                disabled={updatingStatus}
                value={selectedMission.status}
                onChange={(e) => {
                  const next = e.target.value as MissionStatus;
                  setUpdatingStatus(true);
                  void onUpdateMission(selectedMission.mission_id, { status: next }).finally(
                    () => setUpdatingStatus(false)
                  );
                }}
                className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs font-semibold text-slate-100 focus:border-sky-500 focus:outline-none"
              >
                {MISSION_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {editing && (
            <form
              onSubmit={(e) => void handleSaveEdit(e)}
              className="rounded border border-slate-700 bg-slate-950/70 p-3 grid gap-2.5 sm:grid-cols-3"
            >
              <input
                type="text"
                required
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                placeholder="Mission title"
                className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100"
              />
              <input
                type="text"
                required
                value={editLocation}
                onChange={(e) => setEditLocation(e.target.value)}
                placeholder="Location"
                className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  placeholder="Incident notes"
                  className="flex-1 rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100"
                />
                <button
                  type="submit"
                  disabled={savingEdit}
                  className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
                >
                  {savingEdit ? "Saving..." : "Save"}
                </button>
              </div>
            </form>
          )}

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Life Detection (PC 2)
              </div>
              <div className="mt-1.5">
                {detection === null ? (
                  <StatusBadge tone="AMBER" label="NOT INTEGRATED" />
                ) : detection.detected ? (
                  <StatusBadge tone="BLUE" label="POTENTIAL SIGNAL" />
                ) : (
                  <StatusBadge tone="AMBER" label="NO SIGNAL / DECOY" />
                )}
              </div>
              <p className="mt-1.5 text-xs text-slate-400">
                {detection?.coordinates
                  ? `(${detection.coordinates.x.toFixed(2)}, ${detection.coordinates.y.toFixed(2)}, ${detection.coordinates.z.toFixed(2)}) m`
                  : "PC 2 module pending integration"}
              </p>
            </div>

            <div className="rounded border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Structural Risk (Local)
              </div>
              <div className="mt-1.5">
                {structure === null ? (
                  <StatusBadge tone="AMBER" label="UNASSESSED" />
                ) : redKeystones.length > 0 ? (
                  <StatusBadge tone="RED" label={`${redKeystones.length} CRITICAL BLOCKS`} />
                ) : (
                  <StatusBadge tone="GREEN" label="NO RED KEYSTONES" />
                )}
              </div>
              <p className="mt-1.5 text-xs text-slate-400">
                {structure
                  ? `${structure.blocks.length} blocks analyzed`
                  : "Run analysis in Structural & 3D"}
              </p>
            </div>

            <div className="rounded border border-slate-800 bg-slate-950/70 p-3">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Shoring FoS (200 kg Load)
              </div>
              <div className="mt-1.5">
                {shoring === null ? (
                  <StatusBadge tone="AMBER" label="NOT EVALUATED" />
                ) : shoring.meets_target_fos ? (
                  <StatusBadge
                    tone="GREEN"
                    label={`FoS ${shoring.factor_of_safety.toFixed(2)} (>= 2.0)`}
                  />
                ) : (
                  <StatusBadge
                    tone="RED"
                    label={`FoS ${shoring.factor_of_safety.toFixed(2)} (< 2.0)`}
                  />
                )}
              </div>
              <p className="mt-1.5 text-xs text-slate-400">
                {shoring
                  ? `${shoring.locations.length} shoring props`
                  : "Evaluate shoring after structural scan"}
              </p>
            </div>

            <div className="rounded border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
              <div className="text-[11px] uppercase tracking-wider text-slate-400">
                Connected LAN Devices
              </div>
              <div className="flex items-center gap-1.5 text-sm font-semibold text-slate-100">
                <Laptop className="h-4 w-4 text-sky-400" />
                <span>{selectedMission.connected_devices.length} registered</span>
              </div>
              <p className="text-xs text-slate-400">
                {selectedMission.incident_notes || "No incident notes recorded"}
              </p>
            </div>
          </div>

          {/* Connected LAN Device Registration & List */}
          <div className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-slate-200">
                Squad Devices Assigned to {selectedMission.mission_id}
              </span>
              <form
                onSubmit={(e) => void handleRegisterDevice(e)}
                className="flex flex-wrap items-center gap-2"
              >
                <input
                  type="text"
                  required
                  value={deviceName}
                  onChange={(e) => setDeviceName(e.target.value)}
                  placeholder="Device name"
                  className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
                />
                <select
                  value={platform}
                  onChange={(e) => setPlatform(e.target.value)}
                  className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
                >
                  <option value="android-mobile">Android Mobile</option>
                  <option value="tablet">Tablet</option>
                  <option value="windows-laptop">Windows Laptop</option>
                  <option value="windows-desktop">Windows Desktop</option>
                </select>
                <button
                  type="submit"
                  disabled={registeringDevice}
                  className="rounded bg-slate-800 border border-slate-700 px-2.5 py-1 text-xs font-semibold text-sky-300 hover:bg-slate-700"
                >
                  {registeringDevice ? "Registering..." : "Register Device"}
                </button>
              </form>
            </div>

            {selectedMission.connected_devices.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {selectedMission.connected_devices.map((d) => (
                  <span
                    key={d.device_id}
                    className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-200"
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                    <strong>{d.device_name}</strong> ({d.platform})
                  </span>
                ))}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Registry + Create Form */}
      <div className="grid gap-4 lg:grid-cols-3">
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
              No missions recorded yet. Create a rescue mission to begin tracking structural and routing states.
            </div>
          ) : (
            <div className="space-y-2.5">
              {missions.map((mission) => {
                const selected = mission.mission_id === selectedMission?.mission_id;
                const confirming = confirmDeleteId === mission.mission_id;
                return (
                  <div
                    key={mission.mission_id}
                    className={`rounded-lg border p-3.5 transition ${
                      selected
                        ? "border-sky-500/60 bg-sky-950/30"
                        : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => onSelectMission(mission.mission_id)}
                        className="flex-1 text-left"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-bold text-sky-300">
                            {mission.mission_id}
                          </span>
                          <span className="text-sm font-semibold text-slate-100">
                            {mission.title}
                          </span>
                          <StatusBadge
                            tone={statusTone(mission.status)}
                            label={mission.status}
                          />
                        </div>
                        <p className="mt-1 text-xs text-slate-400">
                          Location: {mission.location}
                        </p>
                      </button>

                      {confirming ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => {
                              void onDeleteMission(mission.mission_id);
                              setConfirmDeleteId(null);
                            }}
                            className="rounded bg-red-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-red-500"
                          >
                            Confirm Delete
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(null)}
                            className="rounded border border-slate-700 bg-slate-800 px-2 py-1 text-[11px] text-slate-300"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(mission.mission_id)}
                          title={`Delete ${mission.mission_id}`}
                          className="rounded border border-slate-800 p-1.5 text-slate-400 transition hover:border-red-500/50 hover:bg-red-950/50 hover:text-red-300"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>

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
                        label={mission.has_route_plan ? "ROUTE PLANNED" : "NO ROUTE"}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
          <div className="flex items-center gap-2">
            <PlusCircle className="h-4 w-4 text-sky-400" />
            <h2 className="text-base font-semibold text-slate-100">
              Create Rescue Mission
            </h2>
          </div>

          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3">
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
    </div>
  );
}
