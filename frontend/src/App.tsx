import { useCallback, useEffect, useState } from "react";

import { ConnectionBanner } from "./components/ConnectionBanner";
import { Layout, type NavSection } from "./components/Layout";
import { SafetyDisclaimer } from "./components/SafetyDisclaimer";
import { DetectionPage } from "./pages/DetectionPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PlanningPage } from "./pages/PlanningPage";
import { ReportsPage } from "./pages/ReportsPage";
import { StructuralPage } from "./pages/StructuralPage";
import { ApiError, rescueApi } from "./services/api";
import type {
  DetectionResultResponse,
  HealthResponse,
  MissionCreate,
  MissionResponse,
  MissionStatus,
  Point3D,
  RoutePlanResponse,
  ShoringResponse,
  StructureAnalysisResponse,
  UploadedArtifactResponse,
} from "./services/types";
import { useMissionSync } from "./services/ws";

export function App() {
  const [section, setSection] = useState<NavSection>("overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);

  const [missions, setMissions] = useState<MissionResponse[]>([]);
  const [selectedMissionId, setSelectedMissionId] = useState<string | null>(null);
  const [missionError, setMissionError] = useState<string | null>(null);

  const [detection, setDetection] = useState<DetectionResultResponse | null>(null);
  const [structure, setStructure] = useState<StructureAnalysisResponse | null>(null);
  const [shoring, setShoring] = useState<ShoringResponse | null>(null);
  const [routes, setRoutes] = useState<RoutePlanResponse | null>(null);
  const [artifacts, setArtifacts] = useState<UploadedArtifactResponse[]>([]);
  const [routeError, setRouteError] = useState<string | null>(null);
  const [structureError, setStructureError] = useState<string | null>(null);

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

  const loadMissionData = useCallback(
    async (mission: MissionResponse | null) => {
      if (!mission) {
        setDetection(null);
        setStructure(null);
        setShoring(null);
        setRoutes(null);
        setArtifacts([]);
        return;
      }
      try {
        const [det, str, sh, rts, arts] = await Promise.all([
          mission.has_detection_result
            ? rescueApi.getDetectionResults(mission.mission_id)
            : Promise.resolve(null),
          mission.has_structural_result
            ? rescueApi.getStructureResults(mission.mission_id)
            : Promise.resolve(null),
          mission.has_structural_result
            ? rescueApi.getShoringResults(mission.mission_id)
            : Promise.resolve(null),
          mission.has_route_plan
            ? rescueApi.getRoutes(mission.mission_id)
            : Promise.resolve(null),
          rescueApi.listArtifacts(mission.mission_id),
        ]);
        setDetection(det);
        setStructure(str);
        setShoring(sh);
        setRoutes(rts);
        setArtifacts(arts.artifacts);
        setRouteError(null);
      } catch {
        // Errors on individual polling handled via health banner
      }
    },
    []
  );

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
        evt.event === "artifact_uploaded")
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

  const handleUpdateStatus = async (missionId: string, status: MissionStatus) => {
    setMissionError(null);
    try {
      const updated = await rescueApi.updateMission(missionId, { status });
      setMissions((prev) =>
        prev.map((m) => (m.mission_id === missionId ? updated : m))
      );
    } catch (err) {
      setMissionError(
        err instanceof ApiError ? err.message : "Failed to update mission status."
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

  const handleRunStructureAnalysis = async (sceneId: string) => {
    if (!selectedMissionId) return;
    setStructureError(null);
    try {
      const res = await rescueApi.analyzeStructure(selectedMissionId, sceneId);
      setStructure(res);
      await refreshSystem();
    } catch (err) {
      setStructureError(
        err instanceof ApiError
          ? err.message
          : "PC 3 Structural Engine unavailable."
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
        200
      );
      setShoring(res);
      await refreshSystem();
    } catch (err) {
      setStructureError(
        err instanceof ApiError
          ? err.message
          : "PC 3 shoring evaluation unavailable."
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
          onUpdateStatus={handleUpdateStatus}
          onDeleteMission={handleDeleteMission}
        />
      )}

      {section === "detection" && (
        <DetectionPage
          mission={selectedMission}
          detection={detection}
          artifacts={artifacts}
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
          routes={routes}
          routeError={routeError}
          onPlanRoute={handlePlanRoute}
        />
      )}

      {section === "reports" && <ReportsPage mission={selectedMission} />}
    </Layout>
  );
}

export default App;
