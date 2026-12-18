# PC1_DEVELOPMENT_ROADMAP — Ordered Execution Plan (Milestones 1–9)

> **Current Focus Note:** Milestones 1 and core Milestone 2 backend scaffolding are already committed in `cfaf7f9`. Per PC 1 Lead direction, PC 2 and PC 3 code will **not** be added here while those developers build their engines; our immediate implementation priority after Phase One approval is **Frontend (`Milestone 3` -> `Milestone 4` -> `Milestone 5`)** and completing remaining PC 1 backend pieces (`BCK-04..06`, `NET-01`).

---

## Milestone 1 — Project Foundation *(Core Complete; Planning Docs Active)*
- **Objective:** Establish Git workflow, environment, `.gitignore`, configuration, and Phase One planning docs.
- **Tasks:** `FND-01`, `FND-02`, `FND-03`, `FND-04`.
- **Dependencies:** None.
- **Deliverables:** `.git`, `.gitignore`, `backend/config.py`, `PC1_MASTER_PLAN.md`, `PC1_TASK_BOARD.md`, `PC1_ARCHITECTURE.md`, `PC1_API_CONTRACTS.md`, `PC1_DEVELOPMENT_ROADMAP.md`, `PC1_DECISIONS.md`.
- **Completion Test:** `git status` clean, `origin/main` synced, all 6 planning docs reviewed & approved.

## Milestone 2 — Backend Foundation *(Core Complete; Remaining PC 1 Endpoints Pending)*
- **Objective:** Deliver modular FastAPI server, SQLite persistence, schemas, error handling, uploads, WebSocket sync, and 3D route planner.
- **Tasks:** `BCK-01..03`, `BCK-07`, `DB-01..03` *(Done in `cfaf7f9`)* + `BCK-04`, `BCK-05`, `BCK-06`, `NET-01`.
- **Dependencies:** Milestone 1.
- **Deliverables:** Working REST + WS backend on `:8000` with SQLite WAL persistence.
- **Completion Test:** `.\venv\Scripts\python.exe -m pytest -v` passes 100% of backend tests.

## Milestone 3 — Frontend Foundation *(Next Active Milestone — FE Priority)*
- **Objective:** Scaffold lightweight offline-capable React + TypeScript + Vite + Tailwind tactical UI shell and typed API/WS client.
- **Tasks:** `FE-01`, `FE-02`, `FE-03`, `FE-04`.
- **Dependencies:** Milestone 1 approval + Milestone 2 `/api/health` and `/api/mission`.
- **Deliverables:** `frontend/` app shell, responsive navigation, `StatusBadge`, `ConnectionBanner`, typed `api.ts` & `ws.ts`.
- **Completion Test:** `npm run build` and `tsc --noEmit` succeed; browser renders tactical shell connected to PC 1 backend.

## Milestone 4 — Rescue Dashboard
- **Objective:** Build complete operational screens for Mission Overview, Life Detection display, Structural Analysis display, Rescue Planning, and Reports.
- **Tasks:** `DSH-01`, `DSH-02`, `DSH-03`, `DSH-04`.
- **Dependencies:** Milestone 3 (`FE-02..04`) and `BCK-05` for live routing.
- **Deliverables:** Interactive Mission CRUD, empty/unavailable state handling (never `GREEN` when missing), and local report export.
- **Completion Test:** End-to-end mission creation, status updates, and display verified against SQLite persistence without fake hardcoded safety outputs.

## Milestone 5 — 3D Rescue Environment
- **Objective:** Build interactive Three.js 3D viewport showing collapsed rubble blocks, victim uncertainty cloud, entry holes, shoring, and extraction routes.
- **Tasks:** `VIS-01`, `VIS-02`, `VIS-03`, `VIS-04`.
- **Dependencies:** Milestone 3 & Milestone 4 data structures.
- **Deliverables:** `frontend/src/3d-viewer/*` with orbit/zoom/inspect and `RED`/`AMBER`/`GREEN` overlays.
- **Completion Test:** Viewport renders sample validated schema fixtures smoothly on desktop and mobile viewports with clickable block inspection.

## Milestone 6 — Engine Integration *(Deferred Until PC 2 & PC 3 Confirm Readiness)*
- **Objective:** Connect live PC 2 (`:8001`) and PC 3 (`:8002`) services over LAN with strict schema validation and disconnect resilience.
- **Tasks:** `INT-01`, `INT-02`, `INT-03`, `INT-04`.
- **Dependencies:** PC 2 & PC 3 sign-off on `PC1_API_CONTRACTS.md` + `BCK-04`.
- **Deliverables:** Live `/api/detection/*` and `/api/structure/*` gateways + disconnect/timeout handling.
- **Completion Test:** Live requests round-trip across PC 1 <-> PC 2 and PC 1 <-> PC 3; disconnecting either PC triggers explicit UI warning without crashing PC 1.

## Milestone 7 — Offline and Mobile
- **Objective:** Guarantee 100% zero-internet operation over local Wi-Fi LAN and mobile browser/PWA usability.
- **Tasks:** `NET-02`, `NET-03`, `MOB-01`, `MOB-02`.
- **Dependencies:** Milestones 3–5.
- **Deliverables:** Bundled local assets (zero CDNs), PWA manifest/SW with honest disconnected banner, `docs/setup.md`.
- **Completion Test:** Android phone/tablet on Wi-Fi LAN (router WAN unplugged) accesses dashboard and 3D viewer.

## Milestone 8 — System Testing
- **Objective:** Execute full system-level QA covering frontend, backend, 3-PC integration, error handling, mobile, and Airplane Mode.
- **Tasks:** `TST-01`, `TST-02`, `TST-03`, `TST-04`.
- **Dependencies:** Milestones 6 & 7.
- **Deliverables:** `reports/INTEGRATION_TEST_REPORT.md` and `reports/OFFLINE_TEST_REPORT.md`.
- **Completion Test:** All automated tests pass and all manual LAN/offline checks are documented honestly with real observed results.

## Milestone 9 — Final Demonstration
- **Objective:** Package 1-command offline startup, rehearsed demo workflow, and final evaluation report.
- **Tasks:** `DEP-01`, `DEP-02`, `DEP-03`.
- **Dependencies:** Milestone 8.
- **Deliverables:** `scripts/start_pc1.ps1`, `docs/demo_runbook.md`, `reports/EVAL_REPORT.md`.
- **Completion Test:** Full offline dry run from cold boot through localization, keystone check, shoring (`FoS >= 2.0`), routing, and mobile sync.
