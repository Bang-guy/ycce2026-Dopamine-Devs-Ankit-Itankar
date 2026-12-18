import type {
  ArtifactType,
  AssistantQueryResponse,
  DetectionAnalyzeRequest,
  DetectionResultResponse,
  DeviceRegistration,
  DeviceResponse,
  HealthResponse,
  MissionCreate,
  MissionListResponse,
  MissionReportResponse,
  MissionResponse,
  MissionUpdate,
  RoutePlanRequest,
  RoutePlanResponse,
  ShoringResponse,
  SolverSettings,
  StructureAnalysisResponse,
  UploadedArtifactListResponse,
  UploadedArtifactResponse,
} from "./types";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function requestJson<T>(
  path: string,
  init?: RequestInit,
  timeoutMs = 8000
): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(path, {
      ...init,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });

    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: unknown };
        if (typeof body.detail === "string") {
          detail = body.detail;
        } else if (body.detail !== undefined) {
          detail = JSON.stringify(body.detail);
        }
      } catch {
        // Non-JSON error body
      }
      throw new ApiError(response.status, detail);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(504, "Request to PC 1 Central Server timed out.");
    }
    throw new ApiError(0, "PC 1 Central Server unreachable over LAN.");
  } finally {
    window.clearTimeout(timer);
  }
}

async function getOptional<T>(path: string): Promise<T | null> {
  try {
    return await requestJson<T>(path);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export const rescueApi = {
  getHealth: () => requestJson<HealthResponse>("/api/health", undefined, 4000),

  listMissions: () => requestJson<MissionListResponse>("/api/mission"),

  createMission: (payload: MissionCreate) =>
    requestJson<MissionResponse>("/api/mission", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMission: (missionId: string) =>
    requestJson<MissionResponse>(`/api/mission/${encodeURIComponent(missionId)}`),

  updateMission: (missionId: string, payload: MissionUpdate) =>
    requestJson<MissionResponse>(`/api/mission/${encodeURIComponent(missionId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteMission: (missionId: string) =>
    requestJson<void>(`/api/mission/${encodeURIComponent(missionId)}`, {
      method: "DELETE",
    }),

  registerDevice: (missionId: string, payload: DeviceRegistration) =>
    requestJson<DeviceResponse>(
      `/api/mission/${encodeURIComponent(missionId)}/devices`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  getDetectionResults: (missionId: string) =>
    getOptional<DetectionResultResponse>(
      `/api/detection/results?mission_id=${encodeURIComponent(missionId)}`
    ),

  analyzeDetection: (payload: DetectionAnalyzeRequest) =>
    requestJson<DetectionResultResponse>("/api/detection/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getStructureResults: (missionId: string) =>
    getOptional<StructureAnalysisResponse>(
      `/api/structure/results?mission_id=${encodeURIComponent(missionId)}`
    ),

  analyzeStructure: (
    missionId: string,
    sceneRef = "synthetic_rubble_01",
    artifactId?: number,
    solver?: SolverSettings
  ) =>
    requestJson<StructureAnalysisResponse>("/api/structure/analyze", {
      method: "POST",
      body: JSON.stringify({
        mission_id: missionId,
        scene_ref: sceneRef,
        artifact_id: artifactId ?? null,
        density_kg_m3: solver?.density_kg_m3 ?? 2400,
        contact_stiffness_n_m: solver?.contact_stiffness_n_m ?? 1_000_000,
        gravity_m_s2: solver?.gravity_m_s2 ?? 9.81,
        synthetic_data: true,
      }),
    }),

  evaluateShoring: (
    missionId: string,
    targetBlockId: string,
    position: { x: number; y: number; z: number },
    capacityKn = 45,
    loadKg = 200
  ) =>
    requestJson<ShoringResponse>("/api/structure/shoring", {
      method: "POST",
      body: JSON.stringify({
        mission_id: missionId,
        load_kg: loadKg,
        proposed_locations: [
          {
            shoring_id: targetBlockId,
            position,
            capacity_kn: capacityKn,
          },
        ],
      }),
    }),

  getShoringResults: (missionId: string) =>
    getOptional<ShoringResponse>(
      `/api/structure/shoring?mission_id=${encodeURIComponent(missionId)}`
    ),

  getRoutes: (missionId: string) =>
    getOptional<RoutePlanResponse>(
      `/api/routes?mission_id=${encodeURIComponent(missionId)}`
    ),

  planRoutes: (payload: RoutePlanRequest) =>
    requestJson<RoutePlanResponse>("/api/routes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMissionReport: (missionId: string) =>
    requestJson<MissionReportResponse>(
      `/api/reports/${encodeURIComponent(missionId)}`
    ),

  listArtifacts: (missionId: string) =>
    requestJson<UploadedArtifactListResponse>(
      `/api/uploads/${encodeURIComponent(missionId)}`
    ),

  uploadArtifact: async (
    missionId: string,
    artifactType: ArtifactType,
    file: File
  ): Promise<UploadedArtifactResponse> => {
    const form = new FormData();
    form.append("artifact_type", artifactType);
    form.append("file", file);

    const response = await fetch(`/api/uploads/${encodeURIComponent(missionId)}`, {
      method: "POST",
      body: form,
    });
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // Ignore parse failure
      }
      throw new ApiError(response.status, detail);
    }
    return (await response.json()) as UploadedArtifactResponse;
  },

  deleteArtifact: (missionId: string, artifactId: number) =>
    requestJson<void>(
      `/api/uploads/${encodeURIComponent(missionId)}/${artifactId}`,
      { method: "DELETE" }
    ),

  queryAssistant: (missionId: string, question: string) =>
    requestJson<AssistantQueryResponse>("/api/assistant", {
      method: "POST",
      body: JSON.stringify({ mission_id: missionId, question }),
    }),
};
