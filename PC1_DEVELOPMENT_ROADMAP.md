# PC1_DEVELOPMENT_ROADMAP — Local Integration & Website Completion

**Current State (`integration/pc2-and-pc3`):**
Core frontend, FastAPI backend, SQLite persistence, Three.js 3D viewer, offline PWA shell, **PC 2 Life Detection Engine** (`life ditection/` on `:8001`), and **PC 3 Structural Intelligence Engine** (`engines/structural/` in `.venv-pc3` on `:8002`) are integrated into the single-PC Rescue OS. Only the final comprehensive **System Testing & QA** milestone and `main` merge remain.

---

## Milestone A — Environment & Auto-Start Stability *(Priority 1)*
- **Objective:** Ensure PC 1 starts backend + local structural engine (`127.0.0.1:8002`) cleanly without manual flags, and report PC 2 honestly as `NOT INTEGRATED` (never `mock/reachable`).
- **Tasks:** `ENV-01`, `STAB-01`, `STAB-02`, `STAB-03`.
- **Completion Test:** Starting `uvicorn backend.main:app` alone brings up healthy `/api/health` (with local structural reachable, PC 2 marked `NOT INTEGRATED`) and `0` console `404`s when selecting a fresh mission.

## Milestone B — Core Structural & Upload Integration Fixes *(Priority 2)*
- **Objective:** Allow uploaded custom `.json` rubble scenes (`ArtifactUploadPanel`) to be analyzed by the local structural engine, and allow editing mission metadata + deleting uploaded artifacts.
- **Tasks:** `CORE-01`, `CORE-02`, `CORE-03`.
- **Completion Test:** Upload a custom `.json` rubble scene -> run structural analysis on it -> verify custom blocks persist in SQLite and render in 3D.

## Milestone C — 3D Viewer & Usability Fixes *(Priority 3 & 4)*
- **Objective:** Fix stale `PlanningPage` state on mission switches, enrich 3D inspector with defects/notes & realistic shoring prop geometry, add lightweight Solver Settings & grounded read-only Advisory Q&A (or clean tab naming).
- **Tasks:** `UX-01`, `UX-02`, `UX-03`, `UX-04`.
- **Completion Test:** Switch missions in Planning & 3D views -> state resets cleanly; inspect block in 3D -> shows defects & reason; run live Chrome desktop + `375x812` mobile inspection with 0 console errors.

## Milestone D — Local PC 2 Life Detection Integration *(Second-to-Last Milestone — Completed)*
- **Objective:** Merge PC 2 (`origin/lak` -> `life ditection/`) into the PC 1 runtime, auto-manage `:8001` alongside PC 3 `:8002` via `ManagedLocalEngine`, expose `POST /api/detection/analyze` via `pc2_gateway.py`, and enable live/synthetic preset & uploaded recording analysis in `DetectionPage.tsx` and `VictimCloudLayer.tsx` (without fabricating human-confirmed `confidence` or `detected: true`).
- **Tasks:** `INT-01`, `INT-02`, `INT-03`.
- **Completion Test:** `tsc --noEmit`, `vite build`, and `py_compile` pass cleanly with PC 2 & PC 3 local managers wired.

## Milestone E — Final Comprehensive Offline, 3-Service E2E & Mobile Testing *(Final Milestone)*
- **Objective:** Execute full 3-service (PC 1 + PC 2 `:8001` + PC 3 `:8002`) pytest, live E2E persistence, Chrome/mobile responsive, and Airplane-Mode verification checklists, update `reports/INTEGRATION_TEST_REPORT.md`, `reports/OFFLINE_TEST_REPORT.md`, and `reports/EVAL_REPORT.md`, and obtain user approval to merge into `main`.
- **Tasks:** `QA-01`, `QA-02`, `QA-03`, `QA-04`.
- **Completion Test:** All backend + PC 2 + PC 3 + 3-server E2E + UI checks pass with observed outputs documented; final `main` merge approved by user.
