# PC1_COMPLETE_WEBSITE_AUDIT — Full System & Website Audit

**Audit Date:** 2026-12-18  
**Branch Audited:** `integration/pc3-cleanup` (`f1bfc8f`)  
**Audit Method:** Live HTTP/API/Static-Asset testing against running local `uvicorn` servers (`127.0.0.1:8000` + `127.0.0.1:8002`), source inspection of all frontend/backend/structural files, `tsc --noEmit`, `vite build`, and `pytest`.  
**Browser Audit Note:** Interactive Chrome DevTools inspection via the `browser` subagent was **blocked** because Chrome remote debugging was not active (`DevToolsActivePort` missing). Live visual layout rendering at `375x812` and WebGL canvas interaction in Chrome remain **visually unverified** until tested in a live browser session.

---

## 1. Pages & Navigation Inventory (`frontend/src/components/Layout.tsx`, `App.tsx`)

SUB-SURFACE uses single-page client state navigation (`NavSection`: `overview`, `detection`, `structural`, `planning`, `reports`) rather than URL routes:

| Section / View | Source Component | Live Load & API Status | Summary of Findings |
|---|---|---|---|
| **Global Shell & Header** | `Layout.tsx`, `ConnectionBanner.tsx`, `SafetyDisclaimer.tsx` | Serves `HTTP 200` from `:8000/` | Works cleanly; however `ConnectionBanner` shows `PC 2 (Life): STANDBY (NO LIVE PC2)` even though PC 2 is not integrated, and `PC 3 (Struct): STANDBY` if `PC3_MODE` is not set to `remote`. |
| **Overview & Missions** | `OverviewPage.tsx` | Wired to `GET/POST/PATCH/DELETE /api/mission` | Mission create, list, select, status dropdown (`CREATED`..`ARCHIVED`), and confirm-delete work against SQLite. **Missing:** editing `title`/`location`/`incident_notes` after creation; UI to register LAN devices (`POST /devices`). |
| **Life Detection (PC 2)** | `DetectionPage.tsx`, `ArtifactUploadPanel.tsx` | Wired to `GET /api/detection/results`, `POST/GET /api/uploads/{id}` | Displays honest `NO PC 2 DATA RECORDED` banner and preserves `.csv`/`.wav`/`.json` uploads with SHA-256. PC 2 analysis is **not integrated** (by design for this stage). **Missing:** delete/download uploaded files. |
| **Structural & 3D (PC 3)** | `StructuralPage.tsx`, `RescueScene3D.tsx` | Wired to `POST /api/structure/analyze`, `POST /api/structure/shoring`, `GET /api/structure/results`, `POST /api/uploads/{id}` | Runs PC 3 analysis (`synthetic_rubble_01`), displays `RED`/`AMBER`/`GREEN` filterable table, computes `200 kg` shoring FoS, and renders Three.js 3D blocks + shoring + entry holes. **Bug/Gap:** uploaded custom `.json` rubble files are saved to `data/uploads/` but `Run PC 3 Analysis` only loads scenarios from `data/rubble/scenarios/` by name; 3D inspector omits block `defects` and `notes`. |
| **Rescue Planning** | `PlanningPage.tsx`, `RescueScene3D.tsx` | Wired to `POST/GET /api/routes` | Computes 3D voxel `A*` route avoiding `RED` blocks and flagging incomplete geometry as `UNCERTAIN`; renders route + entry holes in 3D. **Bug:** `entryHoleId` and `targetX/Y/Z` `useState` do not re-sync when switching missions or receiving new structural/detection results (`PlanningPage.tsx:34-41`). |
| **Advisory & Reports** | `ReportsPage.tsx` | Wired to `GET /api/reports/{mission_id}` | Renders SQLite-backed Markdown report and exports `.md` and `.json` files offline. **Placeholder/Missing:** Tab is titled *"Advisory & Reports"*, and `backend/schemas/assistant.py` exists, but **no AI Q&A route (`/api/assistant`) or chat UI exists**. |
| **Settings** | *(None)* | Missing | No Settings view exists to configure solver parameters (`density_kg_m3`, `contact_stiffness_n_m`, `load_kg`) or inspect local server/storage paths. |

---

## 2. Interactive Controls Inventory

| View | Control | Type | Status | Notes |
|---|---|---|---|---|
| Global | 5 Desktop Sidebar / Mobile Bottom Tabs | Navigation buttons | **WORKING** | Verified in `Layout.tsx`; mobile bar fixed at bottom (`pb-24` clearance). |
| Global | `Refresh Status` | Button | **WORKING** | Re-fetches `/api/health` and `/api/mission`. |
| Overview | `Create Rescue Mission` form (`Title`, `Location`, `Notes`, `Initialize Mission`) | Form + Submit | **WORKING** | Live `POST /api/mission` -> `201 Created`, persisted in `data/subsurface.db`. |
| Overview | Mission card select | Button | **WORKING** | Switches active mission and triggers data load. |
| Overview | `Status` dropdown (`CREATED..ARCHIVED`) | Select | **WORKING** | Live `PATCH /api/mission/{id}` -> `200 OK` persisted in SQLite. |
| Overview | Trash icon + `Confirm Delete` / `Cancel` | Buttons | **WORKING** | Live `DELETE /api/mission/{id}` -> `204 No Content`. |
| Overview | Edit Title / Location / Notes | Controls | **NOT IMPLEMENTED** | Backend `PATCH` supports them; UI lacks edit inputs. |
| Overview | Connected Devices registration | List/Action | **PARTIALLY WORKING** | Displays count (`0 registered`), no device list details or register UI. |
| Detection | `Upload File` (`.csv,.wav,.json`) | File input | **WORKING** | Validated by `POST /api/uploads/{id}` with SHA-256. |
| Detection | Run PC 2 Analysis | Action | **NOT IMPLEMENTED** | Deferred (PC 2 not integrated yet). |
| Structural | Scene ID input + `Run PC 3 Analysis` | Input + Button | **PARTIALLY WORKING** | Works for `synthetic_rubble_01` when `:8002` is running with `PC3_MODE=remote`; ignores uploaded rubble files and fails `503` if `:8002` wasn't started manually. |
| Structural | Tier filter (`ALL`, `RED`, `AMBER`, `GREEN`) | Filter buttons | **WORKING** | Filters `filteredBlocks` table client-side. |
| Structural | `Prop Capacity (kN)` + `Evaluate Shoring` | Input + Button | **WORKING** | Calls `POST /api/structure/shoring`, computes real FoS under `200 kg` load (`FoS: 3.729` tested at `80 kN` -> `Meets >= 2.0: True`). |
| Structural | 3D Canvas Orbit / Zoom / Click Block / `Reset View` | Three.js WebGL | **PARTIALLY WORKING** | Implemented with `OrbitControls`, `Raycaster`, and `disposeObject3D`; inspector omits defects/reason; fixed `1.4 m` shoring cylinders; live Chrome interaction blocked (`DevToolsActivePort` missing). |
| Planning | `Entry Hole` select, Target `X/Y/Z`, `Clearance`, `Compute Candidate Route` | Form + Submit | **PARTIALLY WORKING** | Backend 3D A* works (`ROUTE_001 len: 4.868`); UI form state does not auto-reset on mission change. |
| Reports | `Export .md` / `Export .json` | Buttons | **WORKING** | Client Blob download from `GET /api/reports/{id}`. |
| Reports | Advisory AI Q&A Assistant | Chat UI | **MISSING** | Only schema `backend/schemas/assistant.py` exists. |

---

## 3. Backend, Database & Offline Audit

- **Startup & Static Serve:** `uvicorn backend.main:app` serves `frontend/dist` (`200 OK` on `/`, `/manifest.webmanifest`, `/sw.js`, `/icon.svg`) and `/api/*`.
- **Database (`data/subsurface.db`):** SQLite WAL mode + `PRAGMA foreign_keys=ON`. Currently holds 1 leftover manual mission (`MISSION_001`, `'Earth Quake'`, `CREATED`) and `0` uploads.
- **Unnecessary 404 Noise (`App.tsx` + `dashboard_data.py`):** Selecting a new mission fires 4 `GET` calls (`/api/detection/results`, `/api/structure/results`, `/api/structure/shoring`, `/api/routes`) that return HTTP `404` before analysis runs, even though `MissionResponse` already carries `has_detection_result`, `has_structural_result`, and `has_route_plan` flags.
- **Default Config Issue (`backend/config.py`):** `pc2_mode` and `pc3_mode` default to `"mock"`. Running `uvicorn backend.main:app` directly does NOT start or connect the local structural engine unless `start_pc1.ps1 -WithStructural` is used.
- **Offline Audit (`NET-03`):** Built `frontend/dist/index.html` and CSS/JS contain **0 external CDN URLs** (verified by `test_frontend_dist_has_zero_external_cdn_links` and CSS URL scan).
