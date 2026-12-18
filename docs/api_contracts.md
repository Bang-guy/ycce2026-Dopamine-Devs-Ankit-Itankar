# SUB-SURFACE — Standardized API Contracts (3-PC Integration)

**Central Server (PC 1):** `http://<PC1_LAN_IP>:8000`  
**Life Detection Engine (PC 2):** `http://<PC2_LAN_IP>:8001`  
**Structural Intelligence Engine (PC 3):** `http://<PC3_LAN_IP>:8002`  

All three PCs communicate over the local Wi-Fi LAN using JSON over HTTP/REST and WebSockets. Zero internet connectivity is required.

---

## 1. Common Conventions & Units

- **Coordinate Frame:** Right-handed 3D Cartesian metres (`x`, `y`, `z` in `m`), where `z` represents vertical elevation/depth relative to the local rubble datum.
- **Displacements:** Explicit field `displacement_cm` (centimetres). Keystone threshold is `displacement_cm > 5.0` (`> 0.05 m`).
- **Mass / Load:** `load_kg` in kilograms (default rescuer load: `200.0 kg`).
- **Stress / Bearing Capacity:** `residual_bearing_capacity_kpa` in kilopascals (`kPa`).
- **Timestamps:** UTC ISO-8601 (`2026-12-18T07:30:00Z`).
- **Standard Envelope Fields (present on all analysis responses):**
  - `mission_id`: `string` (e.g., `"MISSION_001"`)
  - `timestamp`: `datetime` (UTC)
  - `source_mode`: `"live" | "mock" | "cached"`
  - `synthetic_data`: `boolean` (`true` whenever synthetic waveforms/scenes or mock outputs are used)
  - `warnings`: `string[]` (surface missing data, incomplete geometry, or degraded mode clearly)

---

## 2. System Health & Connectivity

### `GET /api/health`
Reports PC 1 SQLite status, configured engine modes (`mock` vs `remote`), and live reachability/latency for PC 2 and PC 3.

```json
{
  "status": "ok",
  "service": "sub-surface-central-os",
  "timestamp": "2026-12-18T07:30:00Z",
  "offline_ready": true,
  "database": { "connected": true, "path": "data/subsurface.db" },
  "engines": {
    "life_detection": { "mode": "mock", "reachable": true, "url": null, "latency_ms": 0.4 },
    "structural": { "mode": "mock", "reachable": true, "url": null, "latency_ms": 0.3 }
  }
}
```

---

## 3. Mission Control (PC 1)

### `GET /api/mission`
Lists all persisted missions ordered by `updated_at` descending.

### `POST /api/mission`
Creates a mission. If `mission_id` is omitted, PC 1 generates `MISSION_001`, `MISSION_002`, etc.

```json
{
  "mission_id": "MISSION_001",
  "title": "Sector 4 Collapsed Wing",
  "location": "Zone B - North Wing",
  "incident_notes": "Three-story reinforced concrete collapse",
  "metadata": { "building_type": "reinforced_concrete" }
}
```

### `GET /api/mission/{mission_id}`
Returns mission record, connected devices, and latest stored detection/structural/route summary flags.

### `PATCH /api/mission/{mission_id}`
Updates `status` (`CREATED | ACTIVE | UNDER_ANALYSIS | RESCUE_PLANNING | COMPLETED | ARCHIVED`), `title`, `location`, `incident_notes`, or `metadata`.

---

## 4. Life Detection Engine (PC 1 <-> PC 2)

PC 1 exposes `/api/detection/*` to the frontend and forwards computation to PC 2 (`POST {PC2_BASE_URL}/analyze`) when `PC2_MODE=remote`.

### `POST /api/detection/analyze`
**Request:**
```json
{
  "mission_id": "MISSION_001",
  "recording_ref": "data/signals/case_01.csv",
  "sampling_rate_hz": 1000.0,
  "propagation_velocity_mps": 1800.0,
  "sensors": [
    { "sensor_id": "S1", "x": 0.0, "y": 0.0, "z": 0.0 },
    { "sensor_id": "S2", "x": 5.0, "y": 0.0, "z": 0.0 },
    { "sensor_id": "S3", "x": 0.0, "y": 5.0, "z": 0.0 },
    { "sensor_id": "S4", "x": 2.5, "y": 2.5, "z": 1.2 }
  ],
  "ground_truth": null,
  "synthetic_data": true
}
```

**Response (`200 OK`):**
```json
{
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T07:31:00Z",
  "source_mode": "live",
  "synthetic_data": true,
  "warnings": [],
  "detected": true,
  "coordinates": { "x": 2.4, "y": 3.1, "z": -3.8 },
  "uncertainty_radius_m": 0.65,
  "confidence": 0.87,
  "localization_error_m": 0.42,
  "signal_type": "potential_human_activity",
  "decoy_rejected": true,
  "snr_db": -6.5,
  "channel_count": 4,
  "processing_metadata": {
    "method": "GCC-PHAT + 3D TDOA",
    "bandpass_hz": [15, 250]
  }
}
```

Allowed `signal_type` values:
`potential_human_activity`, `generator_noise`, `floodwater_noise`, `environmental_vibration`, `unknown`.

### `GET /api/detection/results?mission_id=MISSION_001`
Returns the latest persisted detection results for `mission_id` from SQLite (with `source_mode: "cached"` when retrieved offline from persistence).

---

## 5. Structural Intelligence Engine (PC 1 <-> PC 3)

PC 1 exposes `/api/structure/*` and forwards computation to PC 3 (`POST {PC3_BASE_URL}/analyze` and `POST {PC3_BASE_URL}/shoring`) when `PC3_MODE=remote`.

### `POST /api/structure/analyze`
**Request:**
```json
{
  "mission_id": "MISSION_001",
  "scene_ref": "data/rubble/scene_01.json",
  "incomplete_geometry": false,
  "synthetic_data": true
}
```

**Response (`200 OK`):**
```json
{
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T07:32:00Z",
  "source_mode": "live",
  "synthetic_data": true,
  "warnings": [
    "GREEN classification satisfies simulation checks only and is not a real-world removal authorization."
  ],
  "incomplete_geometry": false,
  "blocks": [
    {
      "block_id": "B12",
      "center": { "x": 2.0, "y": 2.5, "z": -1.5 },
      "dimensions": { "width": 1.4, "height": 0.6, "depth": 1.2 },
      "classification": "RED",
      "displacement_cm": 7.4,
      "keystone": true,
      "residual_bearing_capacity_kpa": 110.0,
      "defects": [
        { "type": "spalling", "severity": "high", "confidence": 0.84 }
      ],
      "notes": "Removal induces >5 cm displacement in upper slab."
    }
  ],
  "entry_holes": [
    { "hole_id": "E1", "position": { "x": 0.5, "y": 0.5, "z": 0.0 }, "clearance_m": 0.9 }
  ],
  "calculation_method": "OpenSeesPy elastic-plastic frame/contact model + PyBullet rigid-body contact check",
  "assumptions": ["Cracked concrete E downgraded by 35%"],
  "limitations": ["Simplified prismatic block contacts"]
}
```

### `POST /api/structure/shoring`
**Request:**
```json
{
  "mission_id": "MISSION_001",
  "load_kg": 200.0,
  "proposed_locations": [
    { "shoring_id": "SH1", "position": { "x": 1.8, "y": 2.2, "z": -1.8 }, "capacity_kn": 45.0 }
  ]
}
```

**Response (`200 OK`):**
```json
{
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T07:33:00Z",
  "source_mode": "live",
  "synthetic_data": true,
  "warnings": [],
  "recommended": true,
  "locations": [
    { "shoring_id": "SH1", "position": { "x": 1.8, "y": 2.2, "z": -1.8 }, "capacity_kn": 45.0 }
  ],
  "factor_of_safety": 2.15,
  "load_kg": 200.0,
  "meets_target_fos": true,
  "calculation_method": "OpenSeesPy static pushover / equilibrium check under 200 kg point load",
  "assumptions": ["Timber/hydraulic prop axial stiffness modeled linearly"],
  "limitations": ["Assumes firm bearing surface at base slab"]
}
```

---

## 6. Rescue Planning (PC 1)

### `POST /api/routes` & `GET /api/routes?mission_id=MISSION_001`
Computes 3D grid A* route from an entry hole to target victim coordinates, blocking `RED` zones and penalizing `AMBER` zones. Sets `uncertain_geometry: true` whenever structural geometry is marked incomplete or missing.

---

## 7. Advisory AI Assistant (PC 1)

### `POST /api/assistant`
Read-only advisory endpoint grounded in persisted mission SQLite records and local SOP documents. Explicitly returns `"Information unavailable in verified mission records"` when requested engineering metrics do not exist.

---

## 8. WebSocket Synchronization (`/api/sync`)

Clients connect to `ws://<PC1_LAN_IP>:8000/api/sync?mission_id=MISSION_001&device_id=android-1`.
Server broadcasts JSON events:
```json
{
  "event": "detection_updated | structure_updated | shoring_updated | route_updated | mission_updated | device_presence",
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T07:34:00Z",
  "payload": {}
}
```

---

## 9. 8-Stage Mission Loop Additions (`mission_id` Append-Only Record)

Every stage appends a timestamped entry to SQLite `mission_stage_events` (`GET /api/mission/{mission_id}/stages`) with `stage`, `timestamp`, `units`, `confidence_or_uncertainty`, and `data_source` (`"simulated" | "real"`):

- **Stage 1 — Macro Triage (`POST /api/triage/analyze`, `GET /api/triage/results?mission_id=...`):** Rule-based structural void/stairwell/lean-to priority scoring (`0–100`). Heuristic only; never claims `"people are here"`.
- **Stage 2 — Structural Pre-Check (`POST /api/structure/analyze` with `stage="STAGE_2_PRECHECK"`):** Returns `RED`/`AMBER`/`GREEN` classifications plus `safe_sensor_zones` (`GREEN` blocks only; missing data remains `AMBER`).
- **Stage 3 & 4 — Sensor Survey & 3D Localization (`POST /api/detection/analyze`):** Returns `survey_status` (`POTENTIAL_DETECTION | NO_DETECTION | UNKNOWN | INSUFFICIENT_DATA`), `zone_clearance: "NOT_CLEARED"`, `coordinates`, and 3-axis `uncertainty_ellipsoid_m`. Never outputs `"confirmed alive"`.
- **Stage 5 — Structural Re-Analysis With Victim Target (`POST /api/structure/analyze` with `victim_target`):** Applies `200 kg` rescuer surcharge over target/corridor blocks and returns `reclassified_keystones`.
- **Stage 6 — Extraction Plan (`POST /api/routes`, `POST /api/structure/shoring`, `POST /api/structure/removal-plan`, `GET /api/structure/removal-plan`):** Structure-aware 3D `A*`, shoring `fos_before` / `fos_after` under `200 kg`, and iterative OpenSeesPy stability re-check after EACH block removal.
- **Stage 7 — Mission Report (`GET /api/reports/{mission_id}`):** Deterministic template report summarizing Stages 1–8 including FoS before/after and removal steps.
- **Stage 8 — Outcome Feedback (`POST /api/outcomes/{mission_id}`, `GET /api/outcomes/{mission_id}`, `DELETE /api/outcomes/{mission_id}/{entry_id}`):** Records `PERSON_FOUND | NOBODY_THERE | MISSED_PERSON_FOUND` and computes `people_rescued`, `correct_detections`, `wrong_detections`, `false_alarms`, `missed_detections`, `precision`, `recall`, and `mean_localization_error_m`, always labelled `SIMULATED`.
