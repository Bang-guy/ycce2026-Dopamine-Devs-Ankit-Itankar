# INTEGRATION_STATUS — SUB-SURFACE 3-PC System Status

**Last Updated:** 2026-12-18  
**Active Cleanup Branch:** `integration/pc3-cleanup` (from `origin/main` `254f7dc`)  
**Pre-Integration Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)  
**Local `main`:** Untouched at `2521814`

---

## 1. PC 1 Status (Central Rescue OS — 16 GB RAM, Python 3.14.6)
- **Milestones Completed (6 / 9):** Foundation (M1), Backend + SQLite + Uploads + 3D A* Routing (M2), Frontend Foundation (M3), Rescue Dashboard (M4), Three.js 3D Viewer (M5), Offline WebSocket `/api/sync` + PWA Shell (M7).
- **PC 3 Gateway Implemented:** `backend/services/pc3_gateway.py` + `backend/routes/structural.py` + UI trigger in `StructuralPage.tsx`.
- **Verified on PC 1:** `16 passed` (`pytest` across PC 1 + `test_pc3_gateway.py`), `tsc --noEmit` & `vite build` passed, `uvicorn` live health + static serve `HTTP 200`.

## 2. PC 2 Integration Status (Life Detection Engine — 8 GB RAM)
- **Status:** **Not Yet Submitted / Pending**
- **Outstanding:** PC 2 branch/code, LAN IP/port (`:8001`), contract confirmation for `/health` and `/analyze`, and Part A 15-case evaluation metrics.

## 3. PC 3 Integration Status (Structural Intelligence Engine — 8 GB RAM, Python 3.11)
- **Status:** **Cleanup & Gateway Adapter Prepared on `integration/pc3-cleanup`**
- **Retained:** `engines/structural/*` (FastAPI `:8002`, scenario loader, Trimesh geometry, OpenSeesPy 2D benchmarks + 1D vertical spring removal surrogate), `synthetic_rubble_01.json`, 3 pytest files, `.gitignore` `.venv-pc3/`.
- **Removed:** Redundant `taniya-frontend/` and `README.md` rewrite.
- **Unverified on PC 1:** PC 3's 3 `openseespy` test files could not run on PC 1's Python `3.14.6` (`ModuleNotFoundError: openseespy`); must run on PC 3's Python `3.11` environment.
- **Incomplete on PC 3:** Real FoS calculation (`>= 2.0`), shoring prop simulation under `200 kg`, defect stiffness downgrade, and 3D contact/PyBullet analysis.

## 4. Shared API Contracts
- `PC1_API_CONTRACTS.md` documents proposed contracts.
- `backend/services/pc3_gateway.py` bridges PC 1's contracts to PC 3's actual `:8002` routes (`/api/structure/scenarios/{scene_id}`, `/api/structure/analyze-removals`, `/api/structure/analyze`, `/api/structure/shoring`).

## 5. Known Conflicts & Remaining Tasks
- [ ] User approval to merge `integration/pc3-cleanup` into `main` (and push).
- [ ] Live 2-PC LAN test between PC 1 (`:8000`) and PC 3 (`:8002` on Python 3.11).
- [ ] Audit & integrate PC 2 (`:8001`) once pushed (`INT-01`, `INT-02`).
- [ ] Execute final 3-PC & Airplane-Mode QA (`INTEGRATION_TEST_REPORT.md`, `OFFLINE_TEST_REPORT.md`, `EVAL_REPORT.md`).
