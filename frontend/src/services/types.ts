export type SourceMode = "live" | "mock" | "cached";

export type RiskTone = "RED" | "AMBER" | "GREEN" | "BLUE";

export type MissionStatus =
  | "CREATED"
  | "ACTIVE"
  | "UNDER_ANALYSIS"
  | "RESCUE_PLANNING"
  | "COMPLETED"
  | "ARCHIVED";

export type SignalType =
  | "potential_human_activity"
  | "generator_noise"
  | "floodwater_noise"
  | "environmental_vibration"
  | "unknown";

export type BlockClassification = "RED" | "AMBER" | "GREEN";

export interface Point3D {
  x: number;
  y: number;
  z: number;
}

export interface Dimensions3D {
  width: number;
  height: number;
  depth: number;
}

export interface EngineHealth {
  mode: string;
  reachable: boolean;
  url: string | null;
  latency_ms: number | null;
  detail: string | null;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
  offline_ready: boolean;
  database: {
    connected: boolean;
    path: string;
  };
  engines: {
    life_detection: EngineHealth;
    structural: EngineHealth;
  };
}

export interface DeviceResponse {
  mission_id: string;
  device_id: string;
  device_name: string;
  platform: string;
  status: string;
  last_seen: string;
}

export interface MissionCreate {
  mission_id?: string;
  title: string;
  location: string;
  incident_notes?: string;
  metadata?: Record<string, unknown>;
}

export interface MissionUpdate {
  title?: string;
  location?: string;
  incident_notes?: string;
  status?: MissionStatus;
  metadata?: Record<string, unknown>;
}

export interface MissionResponse {
  mission_id: string;
  title: string;
  location: string;
  incident_notes: string;
  status: MissionStatus;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  has_detection_result: boolean;
  has_structural_result: boolean;
  has_route_plan: boolean;
  connected_devices: DeviceResponse[];
}

export interface MissionListResponse {
  count: number;
  missions: MissionResponse[];
}

export interface SensorPosition {
  sensor_id: string;
  x: number;
  y: number;
  z: number;
}

export interface DetectionAnalyzeRequest {
  mission_id: string;
  recording_ref?: string;
  artifact_id?: number | null;
  sampling_rate_hz?: number;
  propagation_velocity_mps?: number;
  sensors?: SensorPosition[];
  synthetic_data?: boolean;
}

export interface DetectionResultResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  synthetic_data: boolean;
  warnings: string[];
  detected: boolean;
  coordinates: Point3D | null;
  uncertainty_radius_m: number | null;
  confidence: number | null;
  localization_error_m: number | null;
  signal_type: SignalType;
  decoy_rejected: boolean;
  snr_db: number | null;
  channel_count: number;
  processing_metadata: Record<string, unknown>;
}

export interface DefectInfo {
  type: string;
  severity: "low" | "medium" | "high" | "critical";
  confidence: number;
}

export interface RubbleBlock {
  block_id: string;
  center: Point3D;
  dimensions: Dimensions3D;
  classification: BlockClassification;
  displacement_cm: number | null;
  keystone: boolean;
  residual_bearing_capacity_kpa: number | null;
  defects: DefectInfo[];
  notes: string;
}

export interface EntryHole {
  hole_id: string;
  position: Point3D;
  clearance_m: number;
}

export interface StructureAnalysisResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  synthetic_data: boolean;
  warnings: string[];
  incomplete_geometry: boolean;
  blocks: RubbleBlock[];
  entry_holes: EntryHole[];
  calculation_method: string;
  assumptions: string[];
  limitations: string[];
}

export interface ShoringLocation {
  shoring_id: string;
  position: Point3D;
  capacity_kn: number;
}

export interface ShoringResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  synthetic_data: boolean;
  warnings: string[];
  recommended: boolean;
  locations: ShoringLocation[];
  factor_of_safety: number;
  load_kg: number;
  meets_target_fos: boolean;
  calculation_method: string;
  assumptions: string[];
  limitations: string[];
}

export interface RescueRoute {
  route_id: string;
  entry_hole_id: string;
  waypoints: Point3D[];
  total_length_m: number;
  risk_level: "LOW" | "MODERATE" | "HIGH" | "UNCERTAIN";
  uncertain_geometry: boolean;
  avoided_red_blocks: string[];
  amber_zones_crossed: string[];
  shoring_required: boolean;
  notes: string;
}

export interface RoutePlanRequest {
  mission_id: string;
  entry_hole_id?: string;
  target?: Point3D;
  clearance_m?: number;
}

export interface RoutePlanResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  synthetic_data: boolean;
  warnings: string[];
  target: Point3D | null;
  routes: RescueRoute[];
}

export interface MissionReportResponse {
  mission_id: string;
  generated_at: string;
  mission: MissionResponse;
  detection: DetectionResultResponse | null;
  structural: StructureAnalysisResponse | null;
  shoring: ShoringResponse | null;
  routes: RoutePlanResponse | null;
  markdown: string;
}

export type ArtifactType = "signal" | "rubble";

export interface UploadedArtifactResponse {
  id: number;
  mission_id: string;
  artifact_type: ArtifactType;
  filename: string;
  stored_path: string;
  size_bytes: number;
  sha256: string;
  created_at: string;
}

export interface UploadedArtifactListResponse {
  mission_id: string;
  count: number;
  artifacts: UploadedArtifactResponse[];
}

export interface DeviceRegistration {
  device_id: string;
  device_name: string;
  platform: string;
}

export interface SolverSettings {
  density_kg_m3: number;
  contact_stiffness_n_m: number;
  gravity_m_s2: number;
  load_kg: number;
}

export interface AssistantCitation {
  source_type: string;
  reference: string;
  excerpt: string;
}

export interface AssistantQueryResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  synthetic_data: boolean;
  warnings: string[];
  answer: string;
  advisory_notice: string;
  llm_backend: string;
  citations: AssistantCitation[];
  missing_data: string | null;
}
