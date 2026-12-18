# INTEGRATION_STATUS — SUB-SURFACE 3-PC System Status

**Last Updated:** 2026-12-18  
**Active Integration Branch:** `integration/pc2-and-pc3`  
**Pre-Integration Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)  
**Local `main`:** Untouched at `2521814` (awaiting explicit user approval after final Testing milestone)

---

## 1. PC 1 Central Rescue OS + Local Structural Engine + Local Life Detection Engine
- **Status:** **Integrated locally on PC 1 (`Milestones A–D` Complete; Final Testing `Milestone E` Next)**
- **Environments:**
  - `.\venv` (`Python 3.14.6`): Central FastAPI (`:8000`) + SQLite + WebSocket `/api/sync` + 3D `A*` Route Planner + Grounded `/api/assistant` + Built PWA (`frontend/dist`) + **PC 2 Life Detection Engine** (`life ditection/service.py` on `127.0.0.1:8001`).
  - `.\.venv-pc3` (`Python 3.11.16` + `openseespy==3.7.0.1`): **PC 3 Structural Intelligence Engine** (`engines.structural.api:app` on `127.0.0.1:8002`).
- **Auto-Startup:** Both `:8001` and `:8002` are managed locally by `ManagedLocalEngine` in `backend/main.py` and configured in `scripts/start_pc1.ps1`.
- **Verification Status:** Pre-final-QA checks verified `tsc --noEmit` + `vite build` + `py_compile`; isolated PC 2 tests previously passed (`34/34`), and full 3-service E2E / pytest / UI testing is queued as the final Testing milestone (`Milestone E`).

## 2. PC 2 Integration Details (`origin/lak` -> `life ditection/`)
- **Status:** **INTEGRATED ON `:8001` (`PC2Gateway` -> `POST /api/detection/analyze`)**
- **Implemented Features:** Signal ingestion (`.csv`/`.wav`/`.json` or channel arrays), bandpass + denoising, FFT/STFT diagnostics, GCC-PHAT + 3D TDOA localization, generator/floodwater decoy rejection.
- **Documented Limitations:** No calibrated human vs non-human classifier is implemented (`detected` returns `False`, `confidence` returns `None`). UI renders `Uncalibrated (N/A)` and displays acoustic localization coordinates as an `AMBER` unverified cloud in 3D until a human activity classifier is added.

## 3. Remaining Actions (Final Milestone E)
- [ ] Run full integrated Testing & QA milestone (`PC 1 + PC 2 + PC 3` pytest suites, live 3-server E2E, browser/mobile viewport & Airplane-Mode checks).
- [ ] Update `reports/INTEGRATION_TEST_REPORT.md`, `reports/OFFLINE_TEST_REPORT.md`, and `reports/EVAL_REPORT.md` with final post-integration test evidence.
- [ ] User approval to merge `integration/pc2-and-pc3` into `main` and push to `origin/main`.
