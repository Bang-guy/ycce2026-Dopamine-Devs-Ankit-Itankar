# PC3_MERGE_REPORT — `integration/pc3-cleanup`

**Date:** 2026-12-18  
**Integration Branch:** `integration/pc3-cleanup` (branched from `origin/main` `254f7dc`)  
**Pre-Integration PC 1 Checkpoint:** `checkpoint/pc1-pre-pc3-2521814` (`2521814`)  
**Local `main`:** Untouched at `2521814` (awaiting final approval before merging)

---

## 1. Git History & Branch Lineage

- Remote `origin/main` (`254f7dc`) contained GitHub PR #4 merging `origin/feature/pc3-structural-foundation` (`833f454`) onto PC 1's `2521814`.
- To avoid modifying `main` directly, `checkpoint/pc1-pre-pc3-2521814` was created at `2521814`, and all cleanup, PC 3 structural fixes, and PC 1 integration work were performed on `integration/pc3-cleanup`.

---

## 2. Retained, Removed & Enhanced Files

### Retained & Enhanced Structural Engine (`engines/structural/*` + `data/rubble/scenarios/*`)
- **Removed duplicate frontend:** Deleted entire `taniya-frontend/` directory (22 files) and restored `README.md` to `2521814`. PC 1's integrated `frontend/` remains intact.
- **Python 3.14 Compatibility (`simulation.py`, `block_removal.py`):** Kept `openseespy` support for Python 3.11 environments while adding an exact NumPy linear stiffness-matrix solver (`K * u = F`) fallback when `openseespy` is absent on PC 1's Python `3.14.6`.
- **Concrete Defect Stiffness Reduction (`block_removal.py`):** Applies conservative stiffness/capacity multipliers (`LOW=0.90x`, `MEDIUM=0.75x`, `HIGH=0.50x`) to damaged rubble blocks.
- **Computed 200 kg Shoring FoS (`shoring.py`, `api.py`, `models.py`):** Computes static equilibrium Factor of Safety (`effective_prop_capacity_kn / tributary_demand_kn` including `200 kg` rescuer load and defect multiplier) when `capacity_kn` is provided, while remaining backward-compatible with explicit `factor_of_safety` inputs.
- **Headless PyBullet Rigid-Body Check (`pybullet_check.py`, `api.py`):** Added `/api/structure/rigid-body-check/{scene_id}` using PyBullet `DIRECT` mode (explicitly documented as non-FEA rigid-body contact verification).
- **Entry Holes & Bearing Capacities (`synthetic_rubble_01.json`):** Added `entry_holes` (`E1`) and `residual_bearing_capacity_kpa` fields.

### PC 1 Integration & Startup
- `backend/services/pc3_gateway.py` & `backend/routes/structural.py` — Full REST adapter to `:8002` (`/api/structure/scenarios/{id}`, `/analyze-removals`, `/analyze`, `/shoring`) with `503`/`504`/`502` handling, `AMBER`/`NO_LOAD_PATH` preservation, SQLite persistence, and `/api/sync` broadcasts.
- `frontend/src/pages/StructuralPage.tsx`, `frontend/src/services/api.ts`, `frontend/src/App.tsx` — Added `Run PC 3 Analysis` and `Evaluate Shoring` controls.
- `scripts/start_pc1.ps1` — Added `-WithStructural` flag to launch both `:8002` and `:8000` (`PC3_MODE=remote`) on PC 1.

---

## 3. Structural Engine Technical Review (Updated)

1. **1D Spring Model (`block_removal.py`):** Solves `K * u = F` for vertical displacements under block dead weight + applied loads, applies defect stiffness multipliers (`0.90`/`0.75`/`0.50`), and detects `NO_LOAD_PATH` disconnections to `"ground"`. Uses OpenSeesPy if installed, else exact `numpy.linalg.solve`.
2. **OpenSeesPy Benchmark (`simulation.py`):** 2D cantilever & midspan support-removal verification benchmarks (requires `openseespy` on Python 3.11; raises explicit `RuntimeError` if absent).
3. **Displacement Source:** Computed by `analyze-removals` (1D spring surrogate) and checked via PyBullet rigid-body settling; missing displacements remain `AMBER`.
4. **FoS & Shoring (`shoring.py`):** Now independently calculates static equilibrium FoS against tributary block weight + `200 kg` rescuer load with defect degradation when prop `capacity_kn` is supplied.
5. **5 cm Keystone Threshold:** `KEYSTONE_DISPLACEMENT_M = 0.05` remains a fixed constant per hackathon criteria (`D > 0.05 m`).

---

## 4. Test Evidence (Honest & Segregated Breakdown)

### Executed & Passed on PC 1 (`Python 3.14.6` / `Node v24.18.0`)
- **Frontend TypeScript (`cd frontend; npm run typecheck`):** **PASSED** (`tsc --noEmit`, 0 errors).
- **Frontend Production Build (`cd frontend; npm run build`):** **PASSED** (`vite build` in `2.87s`, `dist/index.html`, `dist/assets/index-DyDv6qsH.js`).
- **Integrated PC 1 + PC 3 Pytest Suite (`tests/test_milestone1.py`, `test_milestone2_uploads.py`, `test_milestone4.py`, `test_milestone7.py`, `test_pc3_gateway.py`, `test_block_removal.py`, `test_structural_api.py`):** **33 PASSED in 3.94s**.
- **Live 2-Process HTTP Integration (`uvicorn backend.main:app` `:8014` <-> `uvicorn engines.structural.api:app` `:8015`):** **PASSED** (`HEALTH:ok PC3_REACHABLE:True BLOCKS:5 FOS:3.729 MEETS_FOS:True ROUTE_LEN:4.868`).

### Partially Failed on PC 1 (Requires `openseespy` on Python 3.11)
- **`tests/test_structural_simulation.py`:** **6 PASSED, 2 FAILED in 0.16s**
  - Passed: all 6 input-validation tests (`test_cantilever_rejects_non_positive_or_non_finite_inputs[...]` and `test_support_removal_rejects_invalid_parameters`).
  - Failed (`RuntimeError: OpenSeesPy is not installed in this Python environment`): `test_opensees_cantilever_matches_elastic_beam_solution` and `test_removing_midspan_support_matches_simply_supported_beam_solution`.
- **Frontend Lint:** Not configured (`frontend/package.json` has `typecheck` and `build`, no separate lint script).

---

## 5. Remaining Limitations & Next Steps

1. **PC 2 Life Detection Engine:** Not yet submitted/integrated (`INT-01`, `INT-02`).
2. **3D FEA vs 1D Surrogate:** Structural removal still uses a 1D vertical linear spring surrogate + headless PyBullet rigid-body contact check (not full 3D nonlinear concrete FEA).
3. **Final QA Reports (`Milestone 8` & `9`):** `reports/INTEGRATION_TEST_REPORT.md`, `reports/OFFLINE_TEST_REPORT.md`, `docs/demo_runbook.md`, and `reports/EVAL_REPORT.md` await PC 2 integration & Airplane-Mode QA.
