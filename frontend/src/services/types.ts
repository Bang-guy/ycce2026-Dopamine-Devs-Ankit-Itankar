export type SourceMode = "live" | "mock" | "cached";

export type DataSource = "simulated" | "real";

export type MissionStageName =
  | "STAGE_1_MACRO_TRIAGE"
  | "STAGE_2_PRECHECK"
  | "STAGE_3_SENSOR_SURVEY"
  | "STAGE_4_LOCALIZATION"
  | "STAGE_5_VICTIM_REANALYSIS"
  | "STAGE_6_EXTRACTION_PLAN"
  | "STAGE_7_MISSION_REPORT"
  | "STAGE_8_OUTCOME_FEEDBACK";

export type SurveyStatus =
  | "POTENTIAL_DETECTION"
  | "NO_DETECTION"
  | "UNKNOWN"
  | "INSUFFICIENT_DATA";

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
  has_triage_result?: boolean;
  has_detection_result: boolean;
  has_structural_result: boolean;
  has_route_plan: boolean;
  has_outcome_feedback?: boolean;
  completed_stages?: MissionStageName[];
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
  zone_id?: string;
  recording_ref?: string;
  artifact_id?: number | null;
  sampling_rate_hz?: number;
  propagation_velocity_mps?: number;
  sensors?: SensorPosition[];
  data_source?: DataSource;
  synthetic_data?: boolean;
}

export interface DetectionResultResponse {
  mission_id: string;
  stage?: MissionStageName | null;
  timestamp: string;
  source_mode: SourceMode;
  data_source?: DataSource;
  synthetic_data: boolean;
  units?: Record<string, string>;
  warnings: string[];
  zone_id?: string | null;
  survey_status: SurveyStatus;
  zone_clearance: "NOT_CLEARED";
  detected: boolean;
  coordinates: Point3D | null;
  uncertainty_radius_m: number | null;
  uncertainty_ellipsoid_m: Point3D | null;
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
  stage?: MissionStageName | null;
  zone_id?: string | null;
  scene_ref?: string | null;
  artifact_id?: number | null;
  timestamp: string;
  source_mode: SourceMode;
  data_source?: DataSource;
  synthetic_data: boolean;
  warnings: string[];
  incomplete_geometry: boolean;
  safe_sensor_zones?: string[];
  victim_target?: Point3D | null;
  reclassified_keystones?: string[];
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
  fos_before?: number | null;
  fos_after?: number | null;
  factor_of_safety: number;
  load_kg: number;
  meets_target_fos: boolean;
  calculation_method: string;
  assumptions: string[];
  limitations: string[];
}

export interface RemovalStepResult {
  step: number;
  removed_block_id: string;
  status: "STABLE" | "KEYSTONE_EXCEEDED" | "NO_LOAD_PATH" | "NO_REMAINING_BLOCKS";
  max_displacement_after_cm: number | null;
  fos_before_step: number | null;
  fos_after_step: number | null;
  stable: boolean;
  disconnected_block_ids: string[];
  notes: string;
}

export interface RemovalPlanResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  data_source?: DataSource;
  fos_before: number | null;
  fos_after: number | null;
  load_kg: number;
  recommended_removal_order: string[];
  steps: RemovalStepResult[];
  caveats: string[];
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
  removal_plan?: RemovalPlanResponse | null;
  routes: RoutePlanResponse | null;
  markdown: string;
}

export type ArtifactType = "signal" | "rubble" | "sitemap";

export interface ZoneInput {
  zone_id: string;
  label: string;
  features: string[];
  floors_above: number;
  accessibility: "easy" | "moderate" | "difficult" | "blocked";
  row: number;
  col: number;
}

export interface ZonePriority {
  zone_id: string;
  label: string;
  priority_score: number;
  priority_tier: "HIGH" | "MEDIUM" | "LOW";
  reasons: string[];
  row: number;
  col: number;
}

export interface TriageAnalyzeResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  data_source?: DataSource;
  heuristic_notice: string;
  warnings: string[];
  artifact_filename?: string | null;
  zones: ZonePriority[];
}

export interface StageLogEntry {
  id: number;
  mission_id: string;
  stage: MissionStageName;
  timestamp: string;
  status: string;
  data_source: DataSource;
  summary: string;
}

export interface MissionStageOverviewResponse {
  mission_id: string;
  completed_stages: MissionStageName[];
  latest_stage: MissionStageName | null;
  stages: StageLogEntry[];
}

export type OutcomeCategory =
  | "PERSON_FOUND"
  | "NOBODY_THERE"
  | "MISSED_PERSON_FOUND";

export interface OutcomeCreateRequest {
  zone_id?: string;
  detection_detected: boolean;
  estimated_coordinates?: Point3D | null;
  actual_coordinates?: Point3D | null;
  distance_error_m?: number | null;
  outcome_category: OutcomeCategory;
  people_found_count: number;
  notes?: string;
  data_source: DataSource;
}

export interface OutcomeEntryResponse {
  id: number;
  mission_id: string;
  zone_id?: string | null;
  detection_detected: boolean;
  estimated_coordinates?: Point3D | null;
  actual_coordinates?: Point3D | null;
  distance_error_m: number | null;
  outcome_category: OutcomeCategory;
  people_found_count: number;
  notes: string;
  data_source: DataSource;
  simulated_label: string;
  created_at: string;
}

export interface OutcomeMetrics {
  people_rescued: number;
  correct_detections: number;
  wrong_detections: number;
  false_alarms: number;
  missed_detections: number;
  precision: number | null;
  recall: number | null;
  mean_localization_error_m: number | null;
}

export interface OutcomeSummaryResponse {
  mission_id: string;
  timestamp: string;
  source_mode: SourceMode;
  data_source: DataSource;
  simulated_notice: string;
  entries: OutcomeEntryResponse[];
  metrics: OutcomeMetrics;
}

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
