# PC3_MERGE_REPORT — `integration/pc3-cleanup`

**Date:** 2026-12-18  
**Integration Branch:** `integration/pc3-cleanup` (branched from `origin/main` `254f7dc`)  
**Pre-Integration PC 1 Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)  
**Local `main`:** Untouched at `2521814` (awaiting final approval before merging)

---

## 1. Git History & Branch Lineage

- Remote `origin/main` (`254f7dc`) contained GitHub PR #4 merging `origin/feature/pc3-structural-foundation` (`833f454`) onto PC 1's `2521814`.
- To avoid modifying `main` directly, `checkpoint/pc1-pre-pc3-2521814` was created at `2521814`, and all cleanup + PC 1 integration work was performed on `integration/pc3-cleanup` starting from `254f7dc`.

---

## 2. Retained vs. Removed Files

### Retained from PC 3 (`engines/structural/*` untouched)
- `engines/structural/__init__.py`
- `engines/structural/README.md`
- `engines/structural/requirements.txt`
- `engines/structural/models.py`
- `engines/structural/scene_loader.py`
- `engines/structural/geometry.py`
- `engines/structural/analysis.py`
- `engines/structural/simulation.py`
- `engines/structural/block_removal.py`
- `engines/structural/api.py`
- `data/rubble/scenarios/synthetic_rubble_01.json`
- `tests/test_block_removal.py`, `tests/test_structural_api.py`, `tests/test_structural_simulation.py`
- `.gitignore` (retains both PC 1 exclusions and PC 3's `.venv-pc3/`)

### Removed / Reverted
- **Removed entire `taniya-frontend/` directory (22 files):** Redundant Vite template demo (`ta-*` prefixes, broken `npm ci` due to `ta-package-lock.json`, proxying directly to `:8002` and bypassing PC 1). PC 1's integrated `frontend/` remains completely intact.
- **Restored `README.md` to `2521814`:** Reverted PC 3's unapproved repository structure rewrite (`taniya-frontend/ta-*`).

### Added on PC 1 for Integration
- `backend/services/pc3_gateway.py` — Translates PC 1 `StructureAnalyzeRequest` / `ShoringRequest` into PC 3's `:8002` endpoints (`/api/structure/scenarios/{id}`, `/api/structure/analyze-removals`, `/api/structure/analyze`, `/api/structure/shoring`), validates schemas, handles `503`/`504`/`502` failures, preserves `AMBER` and `NO_LOAD_PATH` warnings, and never fabricates FoS or safety.
- `backend/routes/structural.py` & `backend/main.py` — Exposes `POST /api/structure/analyze` and `POST /api/structure/shoring` with `/api/sync` WebSocket broadcasts.
- `frontend/src/services/api.ts`, `frontend/src/pages/StructuralPage.tsx`, `frontend/src/App.tsx` — Adds live PC 3 analysis trigger (`Run PC 3 Analysis`) with honest error display.
- `tests/test_pc3_gateway.py` — Gateway translation, timeout, unreachable `503`, and incomplete shoring tests.

---

## 3. Structural Engine Technical Review (Section 5)

1. **What the 1D spring model (`block_removal.py`) actually calculates:** Builds an OpenSeesPy 1D vertical (`-ndm 1 -ndf 1`) linear elastic `zeroLength` spring network (`uniaxialMaterial("Elastic", 1, k)`) loaded by block gravity weight (`volume * density * g + applied_loads_n`). Removes each block one at a time, runs a graph reachability check to `"ground"` (reporting `NO_LOAD_PATH` without inventing displacement if any remaining block loses ground support), and solves post-removal vertical nodal displacements for connected cases. Excludes 3D contact geometry, friction, compression-only contact (springs carry tension), rotation, cracking, and material failure.
2. **What the OpenSeesPy benchmark (`simulation.py`) actually simulates:** Two 2D linear elastic beam benchmarks (`elasticBeamColumn`): a cantilever tip deflection test and a 2-element simply-supported beam with midspan support removal (`200 kg * 9.81 N`), checked against Euler-Bernoulli analytical formulas. These verify OpenSeesPy installation/units only and are not rubble-block models.
3. **Whether displacement is computed or assumed:** `/api/structure/analyze-removals` computes 1D vertical spring displacements from user-supplied `density_kg_m3`, `contact_stiffness_n_m`, and `gravity_m_s2`. `/api/structure/analyze` requires externally supplied `simulated_displacements_m` and classifies any block missing a displacement as `AMBER`.
4. **Whether Factor of Safety (FoS) is independently calculated:** **No.** `evaluate_shoring` in `analysis.py` only inspects caller-supplied `factor_of_safety` floats against `>= 2.0`.
5. **Whether shoring is physically simulated or merely ranked:** **Merely ranked.** No OpenSeesPy shoring prop simulation or load redistribution exists yet.
6. **Whether the 5 cm keystone threshold is configurable and justified:** `KEYSTONE_DISPLACEMENT_M = 0.05` is hardcoded as a module constant in both `analysis.py` and `block_removal.py` (not configurable via request parameters), aligned with the hackathon threshold (`D > 0.05 m`).

---

## 4. Test Evidence (Honest & Segregated Breakdown)

### Executed & Passed on PC 1 (`Python 3.14.6` / `Node v24.18.0`)
- **Frontend TypeScript (`cd frontend; npm run typecheck`):** **PASSED** (`tsc --noEmit`, 0 errors).
- **Frontend Production Build (`cd frontend; npm run build`):** **PASSED** (`vite build` in `4.42s`, `dist/index.html`, `dist/assets/index-CWYDmTGy.js`).
- **PC 1 Backend + PC 3 Gateway Tests (`.\venv\Scripts\python.exe -m pytest -v tests/test_milestone1.py tests/test_milestone2_uploads.py tests/test_milestone4.py tests/test_milestone7.py tests/test_pc3_gateway.py`):** **16 PASSED in 2.41s**.
- **Integrated Backend Startup & Health Check (`uvicorn backend.main:app` on `:8013`):** **PASSED** (`HEALTH:200 INDEX:200`).

### Failed / Not Executed on PC 1 (Environment & Tooling Separation)
- **Frontend Lint (`frontend/`):** **Not configured** — `frontend/package.json` defines `typecheck` and `build`, with no `lint` script installed.
- **PC 3 Structural Engine Tests (`tests/test_block_removal.py`, `tests/test_structural_api.py`, `tests/test_structural_simulation.py`):** **3 collection errors on PC 1** (`ModuleNotFoundError: No module named 'openseespy'`).
  - **Requires Python 3.11 + `openseespy==3.7.0.1`:** These 3 test files were NOT executed on PC 1 because PC 1 has Python `3.14.6` only and PC 3's `openseespy` dependency belongs in PC 3's Python `3.11` environment (`.venv-pc3`).
- **Live PC 1 <-> PC 3 LAN Integration (`:8000` <-> `:8002`):** **Not executed yet** — awaiting PC 3 running live on LAN (`PC3_MODE=remote`). Gateway logic was tested via `httpx.MockTransport` and live unreachable `503` check.

---

## 5. Remaining Issues & Next Recommended Tasks for PC 3

1. **Compute FoS & Shoring Simulation:** Implement real OpenSeesPy shoring prop simulation under the `200 kg` rescuer load (`FoS >= 2.0`) instead of ranking pre-supplied numbers.
2. **Concrete Defect Stiffness Downgrade:** Map concrete defect severity (`LOW`/`MEDIUM`/`HIGH`) to justified stiffness/capacity degradation rather than only flagging `AMBER`.
3. **3D Contact / PyBullet Simulation & Entry Holes:** Add rigid-body / 3D rubble contact checks and expose `entry_holes` so PC 1's 3D viewer and route planner can consume real access points.
4. **Live LAN Test (`:8002`):** Run `.\.venv-pc3\Scripts\python.exe -m pytest .\tests -q` and start `uvicorn engines.structural.api:app --host 0.0.0.0 --port 8002` on PC 3 for live 2-PC LAN verification.
