import type {
  HealthResponse,
  MissionCreate,
  MissionListResponse,
  MissionResponse,
  MissionUpdate,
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
        const body = (await response.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // Non-JSON error body
      }
      throw new ApiError(response.status, detail);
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
};
