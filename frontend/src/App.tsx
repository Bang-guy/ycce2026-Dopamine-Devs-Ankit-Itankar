import { useCallback, useEffect, useState } from "react";

import { ConnectionBanner } from "./components/ConnectionBanner";
import { Layout, type NavSection } from "./components/Layout";
import { SafetyDisclaimer } from "./components/SafetyDisclaimer";
import { StageProgressBar } from "./components/StageProgressBar";
import { DetectionPage } from "./pages/DetectionPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PlanningPage } from "./pages/PlanningPage";
import { ReportsPage } from "./pages/ReportsPage";
import { DEFAULT_SOLVER_SETTINGS, SettingsPage } from "./pages/SettingsPage";
import { StructuralPage } from "./pages/StructuralPage";
import { TriagePage } from "./pages/TriagePage";
import { ApiError, rescueApi } from "./services/api";
import type {
  DetectionResultResponse,
  DeviceRegistration,
  HealthResponse,
  MissionCreate,
  MissionResponse,
  MissionUpdate,
  Point3D,
  RemovalPlanResponse,
  RoutePlanResponse,
  ShoringResponse,
  SolverSettings,
  StructureAnalysisResponse,
  TriageAnalyzeResponse,
  UploadedArtifactResponse,
  ZoneInput,
} from "./services/types";
import { useMissionSync } from "./services/ws";

const SOLVER_STORAGE_KEY = "subsurface_solver_settings";

function loadInitialSolverSettings(): SolverSettings {
  try {
    const raw = window.localStorage.getItem(SOLVER_STORAGE_KEY);
    if (raw) {
      return { ...DEFAULT_SOLVER_SETTINGS, ...(JSON.parse(raw) as Partial<SolverSettings>) };
    }
  } catch {
    // Ignore invalid stored JSON
  }
  return DEFAULT_SOLVER_SETTINGS;
}

export function App() {
  const [section, setSection] = useState<NavSection>("overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);

  const [missions, setMissions] = useState<MissionResponse[]>([]);
  const [selectedMissionId, setSelectedMissionId] = useState<string | null>(null);
  const [missionError, setMissionError] = useState<string | null>(null);

  const [triage, setTriage] = useState<TriageAnalyzeResponse | null>(null);
  const [detection, setDetection] = useState<DetectionResultResponse | null>(null);
  const [structure, setStructure] = useState<StructureAnalysisResponse | null>(null);
  const [shoring, setShoring] = useState<ShoringResponse | null>(null);
  const [removalPlan, setRemovalPlan] = useState<RemovalPlanResponse | null>(null);
  const [routes, setRoutes] = useState<RoutePlanResponse | null>(null);
  const [artifacts, setArtifacts] = useState<UploadedArtifactResponse[]>([]);
  const [triageError, setTriageError] = useState<string | null>(null);
  const [detectionError, setDetectionError] = useState<string | null>(null);
  const [routeError, setRouteError] = useState<string | null>(null);
  const [structureError, setStructureError] = useState<string | null>(null);
  const [solverSettings, setSolverSettings] = useState<SolverSettings>(
    loadInitialSolverSettings
  );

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
      setSelectedMissionId((prev) => {
        if (prev && m.missions.some((item) => item.mission_id === prev)) {
          return prev;
        }
        return m.missions[0]?.mission_id ?? null;
      });
    } catch (err) {
      const message =
        err instanceof ApiError ? err.message : "Unable to reach PC 1 Central Server.";
      setHealthError(message);
      setHealth(null);
    } finally {
      setHealthLoading(false);
    }
  }, []);

  const loadMissionData = useCallback(async (mission: MissionResponse | null) => {
    if (!mission) {
      setTriage(null);
      setDetection(null);
      setStructure(null);
      setShoring(null);
      setRemovalPlan(null);
      setRoutes(null);
      setArtifacts([]);
      return;
    }
    try {
      const [tr, det, str, sh, rem, rts, arts] = await Promise.all([
        mission.has_triage_result
          ? rescueApi.getTriageResults(mission.mission_id)
          : Promise.resolve(null),
        mission.has_detection_result
          ? rescueApi.getDetectionResults(mission.mission_id)
          : Promise.resolve(null),
        mission.has_structural_result
          ? rescueApi.getStructureResults(mission.mission_id)
          : Promise.resolve(null),
        mission.has_structural_result
          ? rescueApi.getShoringResults(mission.mission_id)
          : Promise.resolve(null),
        mission.has_structural_result
          ? rescueApi.getRemovalPlan(mission.mission_id)
          : Promise.resolve(null),
        mission.has_route_plan
          ? rescueApi.getRoutes(mission.mission_id)
          : Promise.resolve(null),
        rescueApi.listArtifacts(mission.mission_id),
      ]);
      setTriage(tr);
      setDetection(det);
      setStructure(str);
      setShoring(sh);
      setRemovalPlan(rem);
      setRoutes(rts);
      setArtifacts(arts.artifacts);
      setTriageError(null);
      setDetectionError(null);
      setRouteError(null);
    } catch {
      // Errors on individual polling handled via health banner
    }
  }, []);

  const selectedMission =
    missions.find((m) => m.mission_id === selectedMissionId) ?? null;

  useEffect(() => {
    void refreshSystem();
  }, [refreshSystem]);

  useEffect(() => {
    void loadMissionData(selectedMission);
  }, [selectedMission, loadMissionData]);

  const syncState = useMissionSync(selectedMissionId ?? "*", (evt) => {
    if (evt.event === "mission_updated") {
      void refreshSystem();
    } else if (
      evt.mission_id &&
      evt.mission_id === selectedMissionId &&
      (evt.event === "route_updated" ||
        evt.event === "detection_updated" ||
        evt.event === "structure_updated" ||
        evt.event === "shoring_updated" ||
        evt.event === "artifact_uploaded" ||
        evt.event === "artifact_deleted")
    ) {
      void refreshSystem();
    }
  });

  const handleCreateMission = async (payload: MissionCreate) => {
    setMissionError(null);
    try {
      const created = await rescueApi.createMission(payload);
      setMissions((prev) => [created, ...prev]);
      setSelectedMissionId(created.mission_id);
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to create mission."
      );
    }
  };

  const handleUpdateMission = async (missionId: string, payload: MissionUpdate) => {
    setMissionError(null);
    try {
      const updated = await rescueApi.updateMission(missionId, payload);
      setMissions((prev) =>
        prev.map((m) => (m.mission_id === missionId ? updated : m))
      );
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to update mission."
      );
    }
  };

  const handleDeleteMission = async (missionId: string) => {
    setMissionError(null);
    try {
      await rescueApi.deleteMission(missionId);
      setMissions((prev) => {
        const remaining = prev.filter((m) => m.mission_id !== missionId);
        if (selectedMissionId === missionId) {
          setSelectedMissionId(remaining[0]?.mission_id ?? null);
        }
        return remaining;
      });
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to delete mission."
      );
    }
  };

  const handleRegisterDevice = async (
    missionId: string,
    payload: DeviceRegistration
  ) => {
    setMissionError(null);
    try {
      await rescueApi.registerDevice(missionId, payload);
      await refreshSystem();
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to register LAN device."
      );
    }
  };

  const handleRunTriage = async (zones: ZoneInput[], artifactId?: number) => {
    if (!selectedMissionId) return;
    setTriageError(null);
    try {
      const res = await rescueApi.analyzeTriage(selectedMissionId, zones, artifactId);
      setTriage(res);
      await refreshSystem();
    } catch (err) {
      setTriageError(
        err instanceof ApiError ? err.message : "Failed to run Stage 1 Macro Triage."
      );
    }
  };

  const handleRunDetectionAnalysis = async (
    recordingRef: string,
    artifactId?: number,
    zoneId?: string
  ) => {
    if (!selectedMissionId) return;
    setDetectionError(null);
    try {
      const res = await rescueApi.analyzeDetection({
        mission_id: selectedMissionId,
        zone_id: zoneId,
        recording_ref: recordingRef,
        artifact_id: artifactId ?? null,
        data_source: "simulated",
        synthetic_data: true,
      });
      setDetection(res);
      await refreshSystem();
    } catch (err) {
      setDetectionError(
        err instanceof ApiError
          ? err.message
          : "Local Life Detection Engine unavailable."
      );
    }
  };

  const handleRunStructureAnalysis = async (
    sceneId: string,
    artifactId?: number,
    victimTarget?: Point3D | null,
    zoneId?: string
  ) => {
    if (!selectedMissionId) return;
    setStructureError(null);
    try {
      const res = await rescueApi.analyzeStructure(
        selectedMissionId,
        sceneId,
        artifactId,
        solverSettings,
        victimTarget,
        zoneId
      );
      setStructure(res);
      await refreshSystem();
    } catch (err) {
      setStructureError(
        err instanceof ApiError
          ? err.message
          : "Local Structural Engine unavailable."
      );
    }
  };

  const handleComputeRemovalPlan = async (propCapacityKn = 60) => {
    if (!selectedMissionId) return;
    setRouteError(null);
    try {
      const res = await rescueApi.planRemovalSequence(
        selectedMissionId,
        propCapacityKn,
        solverSettings.load_kg
      );
      setRemovalPlan(res);
      await refreshSystem();
    } catch (err) {
      setRouteError(
        err instanceof ApiError
          ? err.message
          : "Removal sequence re-check failed."
      );
    }
  };

  const handleEvaluateShoring = async (blockId: string, capacityKn: number) => {
    if (!selectedMissionId || !structure) return;
    setStructureError(null);
    const blk = structure.blocks.find((b) => b.block_id === blockId);
    if (!blk) return;
    try {
      const res = await rescueApi.evaluateShoring(
        selectedMissionId,
        blockId,
        blk.center,
        capacityKn,
        solverSettings.load_kg
      );
      setShoring(res);
      await refreshSystem();
    } catch (err) {
      setStructureError(
        err instanceof ApiError
          ? err.message
          : "Shoring evaluation unavailable."
      );
    }
  };

  const handlePlanRoute = async (
    target: Point3D,
    entryHoleId?: string,
    clearanceM?: number
  ) => {
    if (!selectedMissionId) return;
    setRouteError(null);
    try {
      const res = await rescueApi.planRoutes({
        mission_id: selectedMissionId,
        entry_hole_id: entryHoleId,
        target,
        clearance_m: clearanceM,
      });
      setRoutes(res);
      await refreshSystem();
    } catch (err) {
      setRouteError(
        err instanceof ApiError ? err.message : "Failed to compute safe route."
      );
    }
  };

  const handleUpdateSolverSettings = (next: SolverSettings) => {
    setSolverSettings(next);
    try {
      window.localStorage.setItem(SOLVER_STORAGE_KEY, JSON.stringify(next));
    } catch {
      // Ignore storage error
    }
  };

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
            syncState={syncState}
            onRefresh={() => void refreshSystem()}
          />
          <SafetyDisclaimer />
          {selectedMission && (
            <StageProgressBar
              completedStages={selectedMission.completed_stages ?? []}
              onNavigateStage={setSection}
            />
          )}
        </div>
      }
    >
      {section === "overview" && (
        <OverviewPage
          missions={missions}
          selectedMission={selectedMission}
          detection={detection}
          structure={structure}
          shoring={shoring}
          missionError={missionError}
          onSelectMission={setSelectedMissionId}
          onCreateMission={handleCreateMission}
          onUpdateMission={handleUpdateMission}
          onDeleteMission={handleDeleteMission}
          onRegisterDevice={handleRegisterDevice}
        />
      )}

      {section === "triage" && (
        <TriagePage
          mission={selectedMission}
          triage={triage}
          artifacts={artifacts}
          triageError={triageError}
          onRunTriage={handleRunTriage}
          onRefreshArtifacts={() => loadMissionData(selectedMission)}
        />
      )}

      {section === "detection" && (
        <DetectionPage
          mission={selectedMission}
          detection={detection}
          structure={structure}
          shoring={shoring}
          routes={routes}
          artifacts={artifacts}
          detectionError={detectionError}
          onRunDetectionAnalysis={handleRunDetectionAnalysis}
          onRefreshArtifacts={() => loadMissionData(selectedMission)}
        />
      )}

      {section === "structural" && (
        <StructuralPage
          mission={selectedMission}
          detection={detection}
          structure={structure}
          shoring={shoring}
          routes={routes}
          artifacts={artifacts}
          solverSettings={solverSettings}
          structureError={structureError}
          onRunStructureAnalysis={handleRunStructureAnalysis}
          onEvaluateShoring={handleEvaluateShoring}
          onRefreshArtifacts={() => loadMissionData(selectedMission)}
        />
      )}

      {section === "planning" && (
        <PlanningPage
          mission={selectedMission}
          detection={detection}
          structure={structure}
          shoring={shoring}
          removalPlan={removalPlan}
          routes={routes}
          routeError={routeError}
          onPlanRoute={handlePlanRoute}
          onComputeRemovalPlan={handleComputeRemovalPlan}
        />
      )}

      {section === "reports" && (
        <ReportsPage
          mission={selectedMission}
          detection={detection}
          onOutcomeChanged={refreshSystem}
        />
      )}

      {section === "settings" && (
        <SettingsPage
          health={health}
          solverSettings={solverSettings}
          onUpdateSolverSettings={handleUpdateSolverSettings}
        />
      )}
    </Layout>
  );
}

export default App;
