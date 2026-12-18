# SESSION_HANDOFF — SUB-SURFACE Account-Switch & Resume Guide

Use this file to resume work seamlessly in a new AI session or account.

---

## 1. Current Git & Milestone Status

- **Repository:** `c:\Users\HP\OneDrive\Desktop\SUB_SURFACE`
- **Active Branch:** `integration/pc2-and-pc3`
- **Local `main`:** Untouched at `2521814` (**do NOT merge or push to `main` without explicit user approval**)
- **Recovery Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)
- **Completed Milestones:**
  - **Milestone A–C:** PC 1 Central Rescue OS + local PC 3 Structural Engine integration + Core/3D/Upload/Assistant fixes
  - **Milestone D (Second-to-Last):** Local PC 2 Life Detection Engine merge (`origin/lak` -> `life ditection/`) + dual local engine auto-management (`:8001` + `:8002`) + frontend `DetectionPage.tsx` & `VictimCloudLayer.tsx` integration
- **Next & Final Milestone:** **Milestone E — Comprehensive Testing, QA & `main` Merge** (`QA-01..QA-04` in `PC1_TASK_BOARD.md`)

---

## 2. Which Files to Read First in a New Session

1. `SESSION_HANDOFF.md` *(this file — complete state & resume instructions)*
2. `PC1_DEVELOPMENT_ROADMAP.md` *(Milestones A–E)*
3. `PC1_TASK_BOARD.md` *(task statuses; `QA-01..QA-04` pending)*
4. `INTEGRATION_STATUS.md` *(3-engine local integration status & limitations)*
5. `PC1_API_CONTRACTS.md` & `PC1_DECISIONS.md` *(contracts & architectural choices)*

> Also read `README.md`, `PROJECT_CONTEXT.md`, and `AGENTS.md` for hackathon requirements, **but NEVER modify those three files unless explicitly instructed**.

---

## 3. Single-PC Runtime Architecture (All 3 Engines Run Locally on PC 1)

| Subsystem | Port | Python / Runtime Environment | Entrypoint / Key Files | Auto-Managed? |
|---|---|---|---|---|
| **PC 1 Central Rescue OS + PWA** | `:8000` | `.\venv` (`Python 3.14.6`) + built `frontend/dist` | `backend/main.py` | Main server |
| **PC 2 Life Detection Engine** | `:8001` | `.\venv` (`Python 3.14.6`) | `life ditection/service.py` (`work_dir="life ditection"`, `service:app`) | Yes (`app.state.life_manager`) |
| **PC 3 Structural Intelligence** | `:8002` | `.\.venv-pc3` (`Python 3.11.16` + `openseespy==3.7.0.1`) | `engines/structural/api.py` (`engines.structural.api:app`) | Yes (`app.state.structural_manager`) |

### One-Command Startup (PowerShell on Windows 11)
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_pc1.ps1
```
*(Add `-Rebuild` only if files inside `frontend\` were modified after the last build.)*

---

## 4. Key Engineering Facts & Known Limitations (Do Not Overlook)

- **PC 2 Life Detection (`life ditection/`):**
  - Folder name has a space and typo (`life ditection/`), and `service.py` uses bare imports (`import life_ingestion`, etc.), so `ManagedLocalEngine` MUST run it with `work_dir = BASE_DIR / "life ditection"` and `app_module = "service:app"`.
  - No calibrated human-activity ML classifier is implemented: PC 2 returns `"detected": false` and `"confidence": null`, while emitting TDOA `coordinates`, `uncertainty_radius_m`, `signal_type`, `decoy_rejected`, and `localization_error_m`.
  - Frontend (`DetectionPage.tsx`, `VictimCloudLayer.tsx`) displays `Uncalibrated (N/A)` for `null` confidence and renders unconfirmed localized coordinates as an `AMBER` sphere/cloud in 3D (never fabricating `detected: true`).
  - Integrated via `backend/services/pc2_gateway.py` (`POST /api/detection/analyze`) supporting uploaded signal artifacts (`.json`/`.csv`/`.wav`) and synthetic test presets (`preset:tdoa_impulse`, `preset:generator_decoy`, `preset:floodwater_noise`).
- **PC 3 Structural Intelligence (`engines/structural/`):**
  - Uses a 1D vertical linear spring-network surrogate with OpenSeesPy (`3.7.0.1` in `.venv-pc3`), defect stiffness multipliers (`LOW=0.90x`, `MEDIUM=0.75x`, `HIGH=0.50x`), `> 5.0 cm` keystone threshold, static equilibrium shoring FoS under `200 kg` rescuer load, and `AMBER` for `NO_LOAD_PATH` / missing displacements.
- **Do Not Modify Without Approval:** `life ditection/` engine internals, `engines/structural/*` engine internals, `README.md`, `PROJECT_CONTEXT.md`, `AGENTS.md`.
- **Windows / Shell Notes:** Shell is Windows PowerShell 5.1 (`;` instead of `&&`). Sandbox blocks `.git/index.lock` writes and loopback socket tests (`TestClient` / `uvicorn`), so git commits and live socket tests require unsandboxed execution when needed.

---

## 5. Exact Next Actions (Milestone E — Final Testing & QA)

Tell the new session: **"Read `SESSION_HANDOFF.md` and run Milestone E (Final Testing & QA)."**

Checklist for Milestone E:
1. Run all unit & API pytest suites:
   - PC 1 tests in `.\venv` (`backend` + `pc2_gateway` + `pc3_gateway`)
   - PC 2 tests + `evaluate_pc2.py` / `blind_evaluate_pc2.py` in `life ditection/` using `.\venv`
   - PC 3 OpenSeesPy structural tests (`tests/test_*.py`) in `.\.venv-pc3`
2. Verify `cd frontend; npm run typecheck; npm run build`.
3. Run a live 3-service E2E check (`:8000` + `:8001` + `:8002`): create mission, upload signal & `.json` rubble scene, run PC 2 Life Detection, run PC 3 Structural Analysis + Shoring, plan 3D route, query grounded Assistant, and verify SQLite persistence across reload.
4. Perform interactive browser/mobile (`375x812`) & offline/Airplane-Mode checks (zero external CDNs, single-port serve).
5. Update `reports/INTEGRATION_TEST_REPORT.md`, `reports/OFFLINE_TEST_REPORT.md`, `reports/EVAL_REPORT.md`, and `PC1_TASK_BOARD.md` with honest observed results.
6. Stop and ask the user for explicit approval before merging `integration/pc2-and-pc3` into `main` and pushing.
