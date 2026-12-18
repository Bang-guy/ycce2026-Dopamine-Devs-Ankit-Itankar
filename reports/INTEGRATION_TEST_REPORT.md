# INTEGRATION_TEST_REPORT — PC 1 + Structural Engine Local Integration

**Date:** 2026-12-18  
**Branch:** `integration/pc3-cleanup`  
**PC 1 Environment:** Windows 11, Python `3.14.6` (`.\venv`), Node `v24.18.0`  
**Structural Environment:** Isolated Python `3.11.16` (`.venv-pc3`) with `openseespy==3.7.0.1`

---

## 1. Executed & Passed Automated Suites

| Suite | Command | Result | Scope |
|---|---|---|---|
| **PC 1 Backend + Gateway + Uploads + Routing + WS + Assistant** | `.\venv\Scripts\python.exe -m pytest -v tests/test_milestone1.py tests/test_milestone2_uploads.py tests/test_milestone4.py tests/test_milestone7.py tests/test_pc3_gateway.py tests/test_milestone_bc.py` | **19 PASSED** (`3.16s`) | Health, Mission CRUD, SQLite persistence, Upload validation & delete, 3D A* Route Planner, WS `/api/sync`, PC3Gateway translation/timeouts/503, custom uploaded scene analysis, grounded `/api/assistant` |
| **Structural Engine + OpenSeesPy Suite** | `.\.venv-pc3\Scripts\python.exe -m pytest -v tests/test_block_removal.py tests/test_structural_api.py tests/test_structural_simulation.py` | **24 PASSED** (`0.73s`) | Scene loading, Trimesh geometry, 1D spring removal surrogate, keystone threshold, OpenSeesPy cantilever & midspan benchmarks |
| **Frontend TypeScript + Vite Build** | `cd frontend; npm run typecheck; npm run build` | **PASSED** (`3.00s`, 0 TS errors) | Strict TS check + production bundle (`frontend/dist/`) |
| **Single-PC Live Auto-Start E2E Workflow** | `uvicorn backend.main:app` (`:8018`) auto-spawning `.venv-pc3` (`:8002`) | **E2E_ALL_PASSED** (`FoS: 3.729`, `RouteLen: 4.868`) | Health (`PC2: not_integrated`, `PC3: local: True`, `openseespy_available: True`), Mission create/edit/device-register, custom JSON upload + structural analyze, `synthetic_rubble_01` analyze, 200 kg shoring FoS, 3D A* route, grounded `/api/assistant`, Markdown report, delete cleanup |

---

## 2. Blocked / Not Executed in This Session

| Check | Status | Reason / Action Required |
|---|---|---|
| **Interactive Chrome DevTools Browser & WebGL Session** | **Blocked / Not Run** | Chrome remote debugging (`DevToolsActivePort`) was inactive on the host (`browser` subagent could not attach). Start `.\scripts\start_pc1.ps1` and verify visually in Chrome/Edge at `http://127.0.0.1:8000`. |
| **PC 2 Life Detection Integration** | **Not Integrated** | PC 2 code/API has not been submitted yet; `/api/health` honestly reports `PC 2: NOT INTEGRATED`. |
