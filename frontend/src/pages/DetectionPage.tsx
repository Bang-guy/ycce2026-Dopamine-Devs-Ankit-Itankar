import { Activity, AlertTriangle, Radio } from "lucide-react";

import { ArtifactUploadPanel } from "../components/ArtifactUploadPanel";
import { StatusBadge } from "../components/StatusBadge";
import type {
  DetectionResultResponse,
  MissionResponse,
  UploadedArtifactResponse,
} from "../services/types";

interface DetectionPageProps {
  mission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  artifacts: UploadedArtifactResponse[];
  onRefreshArtifacts: () => Promise<void>;
}

export function DetectionPage({
  mission,
  detection,
  artifacts,
  onRefreshArtifacts,
}: DetectionPageProps) {
  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to inspect Life Detection results.
      </div>
    );
  }

  if (!detection) {
    return (
      <div className="space-y-4">
        <ArtifactUploadPanel
          missionId={mission.mission_id}
          artifactType="signal"
          title="Sensor Waveform Recordings (PC 2 Input)"
          accept=".csv,.wav,.json"
          artifacts={artifacts}
          onUploaded={onRefreshArtifacts}
        />

        <section className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-400" />
              <h2 className="text-base font-semibold text-slate-100">
                Life Detection Console — {mission.mission_id}
              </h2>
            </div>
            <StatusBadge tone="AMBER" label="NO PC 2 DATA RECORDED" />
          </div>
          <p className="text-sm text-slate-300">
            No waveform localization results from <strong>PC 2 (Life Detection Engine)</strong> are stored for this mission yet. Live integration is scheduled for Milestone 6 once PC 2 confirms the proposed API contract in <code className="text-sky-300">PC1_API_CONTRACTS.md</code>.
          </p>
          <p className="text-xs text-slate-400">
            Operational rule: Absence of a signal never confirms zero survivors; absence of an error never implies safety.
          </p>
        </section>
      </div>
    );
  }

  const confidencePct = Math.round(detection.confidence * 100);

  return (
    <div className="space-y-4">
      <ArtifactUploadPanel
        missionId={mission.mission_id}
        artifactType="signal"
        title="Sensor Waveform Recordings (PC 2 Input)"
        accept=".csv,.wav,.json"
        artifacts={artifacts}
        onUploaded={onRefreshArtifacts}
      />
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-sky-400" />
            <h2 className="text-base font-semibold text-slate-100">
              Life Detection Results — {mission.mission_id}
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge
              tone={detection.detected ? "BLUE" : "AMBER"}
              label={detection.detected ? "POTENTIAL HUMAN SIGNAL" : "NO LIFE SIGNAL"}
            />
            <StatusBadge
              tone={detection.decoy_rejected ? "GREEN" : "AMBER"}
              label={detection.decoy_rejected ? "DECOYS REJECTED" : "DECOY CHECK UNVERIFIED"}
            />
            {detection.synthetic_data && (
              <StatusBadge tone="AMBER" label="SYNTHETIC DATA" />
            )}
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Estimated Coordinates (m)</div>
            <div className="mt-1 font-mono text-base font-bold text-sky-300">
              {detection.coordinates
                ? `X: ${detection.coordinates.x.toFixed(2)}  Y: ${detection.coordinates.y.toFixed(2)}  Z: ${detection.coordinates.z.toFixed(2)}`
                : "UNAVAILABLE"}
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Uncertainty: ±{detection.uncertainty_radius_m ?? "N/A"} m
            </div>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Detection Confidence</div>
            <div className="mt-1 font-mono text-xl font-bold text-slate-100">
              {confidencePct}%
            </div>
            <div className="mt-2 h-2 w-full rounded-full bg-slate-800">
              <div
                className="h-2 rounded-full bg-sky-500"
                style={{ width: `${confidencePct}%` }}
              />
            </div>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Signal Classification</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-100">
              {detection.signal_type}
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Channels: {detection.channel_count} | SNR: {detection.snr_db ?? "N/A"} dB
            </div>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Localization Error (vs GT)</div>
            <div className="mt-1 font-mono text-base font-bold text-slate-100">
              {detection.localization_error_m !== null
                ? `${detection.localization_error_m.toFixed(2)} m`
                : "N/A (Blind Case)"}
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Source: {detection.source_mode.toUpperCase()}
            </div>
          </div>
        </div>

        {detection.warnings.length > 0 && (
          <div className="rounded border border-amber-500/40 bg-amber-950/30 p-3 text-xs text-amber-200 space-y-1">
            {detection.warnings.map((w, idx) => (
              <div key={idx} className="flex items-center gap-1.5">
                <Radio className="h-3.5 w-3.5 shrink-0" />
                <span>{w}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
