# INTEGRATION_STATUS — SUB-SURFACE 3-PC System Status

**Last Updated:** 2026-12-18  
**Active Cleanup Branch:** `integration/pc3-cleanup`  
**Pre-Integration Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)  
**Local `main`:** Untouched at `2521814`

---

## 1. PC 1 Status (Central Rescue OS — 16 GB RAM, Python 3.14.6)
- **Milestones Completed (6 / 9) + Structural Integration Ready:** Foundation (M1), Backend + SQLite + Uploads + 3D A* Routing (M2), Frontend Foundation (M3), Rescue Dashboard (M4), Three.js 3D Viewer (M5), Offline WebSocket `/api/sync` + PWA Shell (M7), plus PC 3 Gateway & UI integration (`INT-03`, `INT-04`).
- **Verified:** `33 passed` (`pytest`), `tsc --noEmit` & `vite build` passed, live 2-process HTTP E2E (`:8014` <-> `:8015`) passed (`HEALTH:ok`, `PC3_REACHABLE:True`, `BLOCKS:5`, `FOS:3.729`, `ROUTE_LEN:4.868`).

## 2. PC 2 Integration Status (Life Detection Engine — 8 GB RAM)
- **Status:** **Not Yet Submitted / Pending**
- **Outstanding:** PC 2 branch/code, `/health` and `/analyze` endpoints, and Part A 15-case evaluation metrics.

## 3. PC 3 Structural Engine Status (Integrated on `integration/pc3-cleanup`)
- **Status:** **Integrated & Running Locally on PC 1 (`:8002`)**
- **Completed:** Duplicate `taniya-frontend/` removed, `README.md` restored, NumPy linear spring fallback added for Python `3.14.6`, defect stiffness multipliers (`0.90/0.75/0.50`), computed `200 kg` shoring FoS (`shoring.py`), PyBullet rigid-body contact check (`pybullet_check.py`), `entry_holes` in `synthetic_rubble_01.json`, and `scripts/start_pc1.ps1 -WithStructural`.
- **Environment Limitation:** 2 OpenSeesPy-specific beam benchmark tests in `tests/test_structural_simulation.py` require `openseespy` (Python 3.11) and fail on PC 1's Python `3.14.6`.

## 4. Remaining Tasks
- [ ] User approval to merge `integration/pc3-cleanup` into `main` (and push).
- [ ] Receive/audit/integrate PC 2 Life Detection Engine (`INT-01`, `INT-02`).
- [ ] Execute final offline & Airplane-Mode QA (`INTEGRATION_TEST_REPORT.md`, `OFFLINE_TEST_REPORT.md`, `EVAL_REPORT.md`).
