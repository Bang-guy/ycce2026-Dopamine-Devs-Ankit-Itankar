import { useState } from "react";
import { Activity, AlertTriangle, Radio } from "lucide-react";

import { RescueScene3D } from "../3d-viewer/RescueScene3D";
import { ArtifactUploadPanel } from "../components/ArtifactUploadPanel";
import { StatusBadge } from "../components/StatusBadge";
import type {
  DetectionResultResponse,
  MissionResponse,
  RoutePlanResponse,
  ShoringResponse,
  StructureAnalysisResponse,
  UploadedArtifactResponse,
} from "../services/types";

interface DetectionPageProps {
  mission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  structure: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  routes: RoutePlanResponse | null;
  artifacts: UploadedArtifactResponse[];
  detectionError: string | null;
  onRunDetectionAnalysis: (
    recordingRef: string,
    artifactId?: number,
    zoneId?: string
  ) => Promise<void>;
  onRefreshArtifacts: () => Promise<void>;
}

export function DetectionPage({
  mission,
  detection,
  structure,
  shoring,
  routes,
  artifacts,
  detectionError,
  onRunDetectionAnalysis,
  onRefreshArtifacts,
}: DetectionPageProps) {
  const [selectedSource, setSelectedSource] = useState("preset:tdoa_impulse");
  const [zoneId, setZoneId] = useState("ZONE_A");
  const [analyzing, setAnalyzing] = useState(false);

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to inspect Life Detection results.
      </div>
    );
  }

  const signalArtifacts = artifacts.filter((a) => a.artifact_type === "signal");

  const handleAnalyze = () => {
    setAnalyzing(true);
    const cleanedZone = zoneId.trim() || undefined;
    if (selectedSource.startsWith("artifact:")) {
      const artifactId = Number(selectedSource.replace("artifact:", ""));
      const art = signalArtifacts.find((a) => a.id === artifactId);
      void onRunDetectionAnalysis(
        art?.filename ?? `artifact:${artifactId}`,
        artifactId,
        cleanedZone
      ).finally(() => setAnalyzing(false));
      return;
    }
    void onRunDetectionAnalysis(selectedSource, undefined, cleanedZone).finally(() =>
      setAnalyzing(false)
    );
  };

  const triggerCard = (
    <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="text-sm font-semibold text-slate-100">
          Stage 3–4: Sensor Survey & 3D Localization (:8001)
        </h2>
        <p className="text-xs text-slate-400">
          Survey per zone using GCC-PHAT + 3D TDOA. Silent zones remain <strong>NOT_CLEARED</strong>; never outputs confirmed alive.
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <input
          type="text"
          value={zoneId}
          onChange={(e) => setZoneId(e.target.value)}
          placeholder="ZONE_A"
          aria-label="Target Zone ID"
          className="w-24 rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
        />
        <select
          value={selectedSource}
          onChange={(e) => setSelectedSource(e.target.value)}
          aria-label="Life detection input source"
          className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
        >
          <option value="preset:tdoa_impulse">
            Synthetic Preset: TDOA Acoustic Impulse (4-ch)
          </option>
          <option value="preset:generator_decoy">
            Synthetic Preset: Generator Decoy Test (50 Hz)
          </option>
          <option value="preset:floodwater_noise">
            Synthetic Preset: Floodwater Turbulence Noise
          </option>
          {signalArtifacts.map((art) => (
            <option key={art.id} value={`artifact:${art.id}`}>
              Uploaded: {art.filename} (#{art.id})
            </option>
          ))}
        </select>
        <button
          type="button"
          disabled={analyzing}
          onClick={handleAnalyze}
          className="rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
        >
          {analyzing ? "Analyzing..." : "Run Life Detection"}
        </button>
      </div>
    </section>
  );

  if (!detection) {
    return (
      <div className="space-y-4">
        {triggerCard}

        {detectionError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {detectionError}
          </div>
        )}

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
            No waveform localization results from <strong>PC 2 (Life Detection Engine :8001)</strong> are stored for this mission yet. Select a synthetic test preset or upload a multi-channel waveform above and click <strong>Run Life Detection</strong>.
          </p>
          <p className="text-xs text-slate-400">
            Operational rule: Absence of a signal never confirms zero survivors; absence of an error never implies safety.
          </p>
        </section>
      </div>
    );
  }

  const confidencePct =
    detection.confidence !== null && Number.isFinite(detection.confidence)
      ? Math.round(detection.confidence * 100)
      : null;

  return (
    <div className="space-y-4">
      {triggerCard}

      {detectionError && (
        <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
          {detectionError}
        </div>
      )}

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
            {detection.zone_id && (
              <StatusBadge tone="BLUE" label={`ZONE: ${detection.zone_id}`} />
            )}
            <StatusBadge
              tone={
                detection.survey_status === "POTENTIAL_DETECTION"
                  ? "BLUE"
                  : "AMBER"
              }
              label={detection.survey_status ?? "UNKNOWN"}
            />
            <StatusBadge tone="AMBER" label={detection.zone_clearance ?? "NOT_CLEARED"} />
            <StatusBadge
              tone={detection.decoy_rejected ? "GREEN" : "AMBER"}
              label={detection.decoy_rejected ? "DECOY REJECTED" : "NON-DECOY / SCREENED"}
            />
            {detection.synthetic_data && (
              <StatusBadge tone="AMBER" label="SIMULATED DATA" />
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
              Ellipsoid (x/y/z):{" "}
              {detection.uncertainty_ellipsoid_m
                ? `±${detection.uncertainty_ellipsoid_m.x.toFixed(2)} / ±${detection.uncertainty_ellipsoid_m.y.toFixed(2)} / ±${detection.uncertainty_ellipsoid_m.z.toFixed(2)} m`
                : `±${detection.uncertainty_radius_m !== null ? detection.uncertainty_radius_m.toFixed(2) : "N/A"} m`}
            </div>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Detection Confidence</div>
            <div className="mt-1 font-mono text-base font-bold text-slate-100">
              {confidencePct !== null ? `${confidencePct}%` : "Uncalibrated (N/A)"}
            </div>
            {confidencePct !== null ? (
              <div className="mt-2 h-2 w-full rounded-full bg-slate-800">
                <div
                  className="h-2 rounded-full bg-sky-500"
                  style={{ width: `${confidencePct}%` }}
                />
              </div>
            ) : (
              <div className="mt-1 text-xs text-amber-300">
                PC 2 omits calibrated human probability
              </div>
            )}
          </div>

          <div className="rounded border border-slate-800 bg-slate-950/70 p-3.5">
            <div className="text-xs text-slate-400">Signal Classification</div>
            <div className="mt-1 font-mono text-sm font-semibold text-slate-100">
              {detection.signal_type}
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Channels: {detection.channel_count} | SNR:{" "}
              {detection.snr_db !== null ? `${detection.snr_db.toFixed(1)} dB` : "N/A"}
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

      <RescueScene3D
        detection={detection}
        structure={structure}
        shoring={shoring}
        routes={routes}
      />
    </div>
  );
}
