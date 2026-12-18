# PC1_API_CONTRACTS — Proposed 3-PC Integration Contracts

> **STATUS: PROPOSED — AWAITING PC 2 & PC 3 DEVELOPER AGREEMENT**  
> PC 1 will **not** assume PC 2 or PC 3 endpoints are final until both developers review, agree on, and confirm these exact JSON structures, units, and LAN ports.

---

## 1. Network Endpoints & Envelope Conventions

| Service | Default LAN Port | Owner |
|---|---|---|
| Central Rescue OS (`PC 1`) | `:8000` | PC 1 Developer |
| Life Detection Engine (`PC 2`) | `:8001` | PC 2 Developer |
| Structural Intelligence Engine (`PC 3`) | `:8002` | PC 3 Developer |

### Standard Units & Metadata
- **Spatial Coordinates:** Right-handed 3D Cartesian **metres (`m`)** (`x`, `y`, `z`).
- **Displacements:** **Centimetres (`cm`)** in `displacement_cm` (keystone threshold `> 5.0 cm`).
- **Load:** **Kilograms (`kg`)** in `load_kg` (target rescuer load `200.0 kg`).
- **Bearing Capacity:** **Kilopascals (`kPa`)** in `residual_bearing_capacity_kpa`.
- **Timestamps:** UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SSZ`).
- **Standard Envelope Fields:** `mission_id`, `timestamp`, `source_mode` (`"live" | "mock" | "cached"`), `synthetic_data` (`boolean`), `warnings` (`string[]`).

### Standard Error Response (All 3 PCs)
```json
{
  "error_code": "ENGINE_UNAVAILABLE | VALIDATION_ERROR | PROCESSING_FAILED",
  "detail": "Human-readable explanation of failure",
  "source": "pc1 | pc2 | pc3",
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T08:00:00Z"
}
```

---

## 2. Contract: PC 1 <-> PC 2 (Life Detection Engine — Integrated on `:8001` via `PC2Gateway`)

> **Implemented Schema Note (`origin/lak` -> `life ditection/service.py`):**  
> PC 2 accepts `POST /analyze` with `channels` (2D waveform samples), `recording_ref`, `sampling_rate_hz`, `propagation_velocity_mps`, `sensors`, `bandpass_hz`, `synchronization`, and optional `ground_truth`. PC 2 currently omits a calibrated human classifier and returns `"detected": false` and `"confidence": null`, while emitting localized `"coordinates"`, `"uncertainty_radius_m"`, `"signal_type"`, `"decoy_rejected"`, and `"localization_error_m"`. PC 1's `PC2Gateway` preserves `"confidence": null` honestly and maps `signal_type` into PC 1's `SignalType` enum.

### 2.1 Health Check — `GET http://<PC2_IP>:8001/health` *(Proposed)*
```json
{
  "status": "ok",
  "engine": "life_detection",
  "version": "0.1.0"
}
```

### 2.2 Signal Analysis Request — `POST http://<PC2_IP>:8001/analyze` *(Proposed)*
PC 1 sends either a path/reference or uploaded file metadata alongside sensor geometry:
```json
{
  "mission_id": "MISSION_001",
  "recording_ref": "case_01.csv",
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
*(Note: If PC 2 prefers multipart `UploadFile` directly for `.csv`/`.wav` instead of `recording_ref`, PC 2 developer should confirm during contract sign-off.)*

### 2.3 Signal Analysis Response (`200 OK`) *(Proposed)*
```json
{
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T08:01:00Z",
  "source_mode": "live",
  "synthetic_data": true,
  "warnings": [],
  "processing_status": "completed",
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
`potential_human_activity` | `generator_noise` | `floodwater_noise` | `environmental_vibration` | `unknown`.

---

## 3. Proposed Contract: PC 1 <-> PC 3 (Structural Intelligence Engine)

### 3.1 Health Check — `GET http://<PC3_IP>:8002/health` *(Proposed)*
```json
{
  "status": "ok",
  "engine": "structural_intelligence",
  "version": "0.1.0"
}
```

### 3.2 Structural Analysis Request — `POST http://<PC3_IP>:8002/analyze` *(Proposed)*
```json
{
  "mission_id": "MISSION_001",
  "scene_ref": "scene_01.json",
  "incomplete_geometry": false,
  "synthetic_data": true
}
```

### 3.3 Structural Analysis Response (`200 OK`) *(Proposed)*
```json
{
  "mission_id": "MISSION_001",
  "timestamp": "2026-12-18T08:02:00Z",
  "source_mode": "live",
  "synthetic_data": true,
  "warnings": [
    "GREEN classification satisfies simulation checks only and is not real-world removal authorization."
  ],
  "processing_status": "completed",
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
      "notes": "Removal induces >5 cm displacement."
    }
  ],
  "entry_holes": [
    { "hole_id": "E1", "position": { "x": 0.5, "y": 0.5, "z": 0.0 }, "clearance_m": 0.9 }
  ],
  "restricted_zones": [
    { "zone_id": "RZ1", "center": { "x": 2.0, "y": 2.5, "z": -1.5 }, "radius_m": 1.0, "reason": "Keystone B12 collapse risk" }
  ],
  "calculation_method": "OpenSeesPy structural model + PyBullet contact verification",
  "assumptions": ["Cracked concrete stiffness reduced per defect severity"],
  "limitations": ["Simplified prismatic block boundaries"]
}
```

### 3.4 Shoring Evaluation — `POST http://<PC3_IP>:8002/shoring` *(Proposed)*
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
  "timestamp": "2026-12-18T08:03:00Z",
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
  "calculation_method": "OpenSeesPy static equilibrium check under 200 kg load",
  "assumptions": ["Prop base bears on intact slab"],
  "limitations": ["Does not model dynamic aftershocks"]
}
```

---

## 4. Phase Two — PC 2 & PC 3 Integration Checklist

Before connecting PC 2 or PC 3 to PC 1, the respective developer must provide and confirm:

### PC 2 Must Provide Before Integration
- [ ] Static LAN IP and listening port (default `:8001`, bound to `0.0.0.0`) with Windows Firewall inbound rule enabled.
- [ ] Confirmation of `/health` and `/analyze` routes and whether sensor recordings are sent as `multipart/form-data` file upload or JSON file reference.
- [ ] Confirmation of exact coordinate system (origin + metres) and `signal_type` enum values.
- [ ] At least 2 sample JSON responses (1 human-activity detection, 1 rejected generator decoy) matching Section 2.3.

### PC 3 Must Provide Before Integration
- [ ] Static LAN IP and listening port (default `:8002`, bound to `0.0.0.0`) with Windows Firewall inbound rule enabled.
- [ ] Confirmation of `/health`, `/analyze`, and `/shoring` routes and input scene format (JSON vs `.obj`/`.ply` upload).
- [ ] Confirmation of `block_id`, `center`, `dimensions`, `classification` (`RED`/`AMBER`/`GREEN`), `displacement_cm`, `keystone` (`> 5 cm`), and `factor_of_safety` fields.
- [ ] Explicit `calculation_method`, `assumptions`, and `limitations` arrays for UI & report transparency.
- [ ] At least 1 sample rubble scene response JSON matching Section 3.3 and Section 3.4.
