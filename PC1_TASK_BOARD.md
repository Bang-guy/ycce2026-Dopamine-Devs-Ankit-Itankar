# PC1_TASK_BOARD — Central Rescue OS Task Tracker

**Status Legend:** `Not Started` | `In Progress` | `Blocked` | `Completed`  
**Priority Legend:** `Critical` | `High` | `Medium` | `Low`

> Note: Tasks `FND-01..04`, `BCK-01..03`, `BCK-07`, `DB-01..03` were completed in commit `cfaf7f9` prior to formalizing this board under the Master Instruction. Remaining work prioritizes **Frontend (Milestones 3–5)** while PC 2 & PC 3 continue engine development.

---

## 1. Project Foundation

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| FND-01 | Inspect repo & toolchain | Audit docs (`README.md`, `context/project_context.md`), Python `venv`, Node/npm | Critical | None | 0.5h | Verified tool versions & missing component list | Python 3.14.6, FastAPI, Node v24.18, npm 12.2.2 verified | Completed |
| FND-02 | Initialize Git & `.gitignore` | Initialize `main`, ignore `venv/`, SQLite WAL/SHM, build artifacts, push to GitHub | Critical | FND-01 | 0.5h | Clean `.git` + `.gitignore` on `origin/main` | `git status` clean, `venv/` & `.db-wal` excluded | Completed |
| FND-03 | Environment & config module | Create `backend/config.py` with LAN bind, SQLite path, PC 2/PC 3 URLs | High | FND-01 | 0.5h | `backend/config.py` | Settings load from env vars and create `data/` dirs | Completed |
| FND-04 | Phase One planning docs | Author `PC1_MASTER_PLAN.md`, `PC1_TASK_BOARD.md`, `PC1_ARCHITECTURE.md`, `PC1_API_CONTRACTS.md`, `PC1_DEVELOPMENT_ROADMAP.md`, `PC1_DECISIONS.md` | Critical | FND-01 | 1.5h | 6 planning markdown files in repo | Approved by PC 1 Lead before further coding | In Progress |

---

## 2. Frontend (Milestone 3 — Next Priority)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| FE-01 | Scaffold Vite + React + TS | Initialize `frontend/` with React, TypeScript, Tailwind CSS, offline-safe config | Critical | FND-04 | 1.0h | `frontend/package.json`, `vite.config.ts`, `tsconfig.json` | `npm run build` succeeds locally with zero errors | Not Started |
| FE-02 | App shell & routing | Tactical dark layout, responsive nav (Overview, Life Detection, Structural, Rescue Plan, Reports/AI) | Critical | FE-01 | 1.5h | `frontend/src/App.tsx`, `Layout.tsx` | Mobile & desktop navigation switch views cleanly | Not Started |
| FE-03 | Typed API & WS client | Strongly-typed fetch wrapper for `/api/*` + reconnectable WebSocket hook for `/api/sync` | Critical | FE-01 | 1.5h | `frontend/src/services/api.ts`, `ws.ts`, `types.ts` | Handles HTTP errors & server disconnect without crashing | Not Started |
| FE-04 | Status & safety components | Reusable `StatusBadge` (`RED`/`AMBER`/`GREEN`/`BLUE`), `ConnectionBanner`, `SafetyDisclaimer` | High | FE-02 | 1.0h | `frontend/src/components/` | Missing data renders `AMBER`/Unavailable, never `GREEN` | Not Started |

---

## 3. Backend (Milestone 2)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| BCK-01 | FastAPI app factory | Modular `create_app()` with CORS for LAN and lifespan DB cleanup | Critical | FND-03 | 0.5h | `backend/main.py`, `backend/dependencies.py` | App boots cleanly with `uvicorn backend.main:app` | Completed |
| BCK-02 | Health & engine probe | `GET /api/health` checking SQLite + PC 2/PC 3 reachability | Critical | BCK-01, DB-01 | 0.5h | `backend/routes/health.py` | Returns `ok` or `degraded` within 2s when engines offline | Completed |
| BCK-03 | Mission Control endpoints | `GET/POST /api/mission`, `GET/PATCH /api/mission/{id}`, `POST /devices` | Critical | BCK-01, DB-02 | 1.0h | `backend/routes/missions.py`, `mission_service.py` | CRUD + 404/409 handling verified via `pytest` | Completed |
| BCK-04 | Global error handling | Standardized JSON error envelopes (`detail`, `error_code`, `timestamp`) for validation/HTTP errors | High | BCK-01 | 0.5h | Exception handlers in `backend/main.py` | 422/404/502 responses match `PC1_API_CONTRACTS.md` | Not Started |
| BCK-05 | 3D Safe Route Planner | `POST/GET /api/routes` using 3D grid A* avoiding `RED` blocks and flagging incomplete geometry | High | BCK-01, DB-02 | 2.0h | `backend/routes/routing.py`, `route_planner.py` | Never routes through `RED` bounding boxes | Not Started |
| BCK-06 | File upload validation | Safe upload endpoint preserving original sensor/rubble files with SHA-256 & size/type checks | High | BCK-01, DB-02 | 1.0h | `backend/routes/uploads.py` | Rejects invalid extensions/empty files; stores metadata in SQLite | Not Started |
| BCK-07 | Shared Pydantic contracts | Envelope, mission, detection, structural, routing, assistant schemas | Critical | FND-03 | 1.0h | `backend/schemas/*.py` | All models validate sample payloads in `pytest` | Completed |

---

## 4. Database (Milestone 2)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| DB-01 | SQLite WAL engine setup | `create_sqlite_engine` with `PRAGMA foreign_keys=ON` and `WAL` mode | Critical | FND-03 | 0.5h | `backend/database/db.py` | Concurrent reads/writes succeed without lock errors | Completed |
| DB-02 | ORM tables & relations | `missions`, `devices`, `detection_results`, `structural_results`, `rescue_routes`, `uploaded_artifacts` | Critical | DB-01 | 1.0h | `backend/database/models.py` | Tables auto-create cleanly; cascade deletes work | Completed |
| DB-03 | Persistence across restarts | Verify SQLite retains mission + device records after app restart | Critical | DB-02, BCK-03 | 0.5h | Test in `tests/test_milestone1.py` | Verified passing in `pytest` | Completed |

---

## 5. Dashboard (Milestone 4)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| DSH-01 | Mission Overview view | Create/select mission, status stepper, active warnings, connected devices, network banner | Critical | FE-02, FE-03, BCK-03 | 2.0h | `frontend/src/pages/OverviewPage.tsx` | Full mission creation & status updates persist in SQLite | Not Started |
| DSH-02 | Life Detection panel | Display victim coordinates, confidence, uncertainty radius, signal type, decoy status, empty/waiting state | Critical | FE-03, FE-04 | 1.5h | `frontend/src/pages/DetectionPage.tsx` | Clearly distinguishes human signal vs decoy vs unavailable | Not Started |
| DSH-03 | Structural Analysis panel | Display RED/AMBER/GREEN block list, displacement (`>5 cm` keystone badge), FoS (`200 kg`), assumptions | Critical | FE-03, FE-04 | 1.5h | `frontend/src/pages/StructuralPage.tsx` | Shows calculation method & caveats; never fakes FoS | Not Started |
| DSH-04 | Rescue Planning & Reports | Trigger route planning, display waypoints/risk/shoring notes, local JSON/Markdown report export | High | FE-03, BCK-05 | 1.5h | `frontend/src/pages/PlanningPage.tsx`, `ReportsPage.tsx` | Displays `UNCERTAIN` warning when geometry incomplete | Not Started |

---

## 6. 3D Visualization (Milestone 5)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| VIS-01 | Three.js rubble viewport | OrbitControls, grid datum, lighting, responsive canvas, click-to-inspect block selection | Critical | FE-01 | 2.0h | `frontend/src/3d-viewer/RescueScene3D.tsx` | Smooth 60fps orbit/zoom with simplified box geometry | Not Started |
| VIS-02 | Structural & defect overlays | Render blocks colored by `RED`/`AMBER`/`GREEN` + keystone highlight + defect tags | Critical | VIS-01, DSH-03 | 1.5h | `frontend/src/3d-viewer/BlockMeshLayer.tsx` | Selecting block highlights ID, displacement, bearing capacity | Not Started |
| VIS-03 | Victim & uncertainty cloud | Render estimated victim marker + translucent uncertainty sphere/cloud from PC 2 output | Critical | VIS-01, DSH-02 | 1.0h | `frontend/src/3d-viewer/VictimCloudLayer.tsx` | Hidden/unmarked when no verified detection exists | Not Started |
| VIS-04 | Entry holes, shoring & routes | Render entry portals, shoring props, and 3D polyline extraction routes | High | VIS-01, DSH-04 | 1.5h | `frontend/src/3d-viewer/RouteAndShoringLayer.tsx` | Visually distinguishes `UNCERTAIN` vs candidate routes | Not Started |

---

## 7. API Integration (Milestone 6 — Coordinated with PC 2 & PC 3)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| INT-01 | PC 2 & PC 3 contract sign-off | Confirm final JSON payloads, URLs, and ports with PC 2 & PC 3 developers | Critical | FND-04 | 1.0h | Signed-off `PC1_API_CONTRACTS.md` | Both developers confirm schema compatibility | Blocked |
| INT-02 | PC 2 Life Detection gateway | `/api/detection/analyze` & `/results` forwarding to PC 2 + saving to SQLite (or explicit 503 if offline) | Critical | INT-01, BCK-01 | 1.5h | `backend/routes/detection.py`, `pc2_client.py` | Live PC 2 payload stored and broadcast over WS | Blocked |
| INT-03 | PC 3 Structural gateway | `/api/structure/analyze` & `/shoring` forwarding to PC 3 + saving to SQLite | Critical | INT-01, BCK-01 | 1.5h | `backend/routes/structural.py`, `pc3_client.py` | Live PC 3 blocks & FoS stored and rendered in 3D | Blocked |
| INT-04 | Engine disconnect handling | Graceful HTTP 503/degraded handling + cached SQLite fallback display without blocking UI | High | INT-02, INT-03 | 1.0h | Error banners + cached tag | Killing PC 2 or PC 3 shows clear warning, no crash | Not Started |

---

## 8. Offline Networking (Milestone 7)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| NET-01 | WebSocket `/api/sync` hub | Broadcast mission/detection/structural/route updates to all LAN browsers | High | BCK-01 | 1.5h | `backend/routes/sync.py`, `ws_manager.py` | Multi-tab/device updates appear within 1s | Not Started |
| NET-02 | LAN bind & firewall setup | Configure `0.0.0.0:8000`, frontend production serve on PC 1, Windows Firewall rules documented | Critical | FE-01, BCK-01 | 1.0h | `docs/setup.md`, startup script | Second device on Wi-Fi LAN loads app & API | Not Started |
| NET-03 | Zero-internet audit | Verify zero CDN fonts/scripts/external calls in frontend & backend | Critical | FE-02, VIS-01 | 1.0h | Local assets only | Network tab shows 0 external requests in Airplane Mode | Not Started |

---

## 9. Mobile Compatibility (Milestone 7)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| MOB-01 | Responsive mobile layout | Touch-friendly tabs, collapsible 3D/list split, readable risk cards on 360px+ viewports | High | DSH-01..04 | 1.5h | Responsive Tailwind styles | Clean layout at 375x812 and tablet widths | Not Started |
| MOB-02 | PWA manifest & service worker | Configure `vite-plugin-pwa` for installable local shell with honest live-server banner | Medium | FE-01, NET-03 | 1.0h | Manifest + SW registration | Offline UI shell loads; shows disconnected banner when server down | Not Started |

---

## 10. Testing (Milestone 8)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| TST-01 | Backend automated test suite | Expand `pytest` for uploads, route planner, WS sync, error handling, engine timeout | Critical | BCK-04..06, INT-04 | 2.0h | `tests/test_milestone*.py` | 100% pass rate on `pytest` | Not Started |
| TST-02 | Frontend build & UI tests | TypeScript strict check (`tsc --noEmit`), production `vite build`, smoke UI tests | High | DSH-01..04, VIS-01..04 | 1.5h | Passing build & test log | Zero TS/build errors | Not Started |
| TST-03 | Live 3-PC integration QA | Test PC 1 + PC 2 + PC 3 over LAN Wi-Fi router; record results | Critical | INT-02, INT-03, NET-02 | 2.0h | `reports/INTEGRATION_TEST_REPORT.md` | All observed passes/failures logged honestly | Blocked |
| TST-04 | Offline & Airplane-Mode QA | Disconnect internet/router WAN; test PC 1 + mobile browser + disconnect recovery | Critical | NET-03, MOB-02 | 1.5h | `reports/OFFLINE_TEST_REPORT.md` | Full workflow completes with zero internet | Not Started |

---

## 11. Final Deployment (Milestone 9)

| Task ID | Task Name | Description | Priority | Dependencies | Est. Effort | Expected Output | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|---|---|
| DEP-01 | Offline startup scripts | PowerShell scripts to start backend + built frontend on LAN with 1 command | High | NET-02 | 0.5h | `scripts/start_pc1.ps1` | Clean startup in <10s without internet | Not Started |
| DEP-02 | Demo scenario & blind run prep | Prepare end-to-end demo runbook covering Mission -> Detection -> Structure -> Shoring -> Route | Critical | TST-03, TST-04 | 1.5h | `docs/demo_runbook.md` | Rehearsed end-to-end without manual DB edits | Not Started |
| DEP-03 | Final system evaluation report | Consolidate PC 1, PC 2, and PC 3 observed metrics & limitations into final report | Critical | TST-03, TST-04 | 1.5h | `reports/EVAL_REPORT.md` | Accurate metrics, limitations, and safety caveats documented | Not Started |
