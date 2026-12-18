# PC3_BRANCH_REVIEW — Audit of `feature/pc3-structural-foundation`

**Audit Date:** 2026-12-18  
**PC 1 Local Integration Branch:** `main` (`2521814`)  
**Cleanup Branch Created:** `integration/pc3-cleanup` (from `origin/main` `254f7dc`; `main` preserved untouched via `checkpoint/pc1-pre-pc3-2521814`)  
**Audited Remote Branch:** `origin/feature/pc3-structural-foundation` (`833f454`)  
**Common Ancestor (`git merge-base main origin/feature/pc3-structural-foundation`):** `9c99538`  
**Important Remote State Finding:** GitHub PR #4 (`254f7dc`) already merged `origin/feature/pc3-structural-foundation` (`833f454`) onto `2521814` on `origin/main`, while local `main` remains safely at `2521814`.

---

## 1. Branch & Commit Information

- **PC 3 Reported Commits Audited:**
  - `f31ff3a` — `Rename frontend to taniya-frontend` (23 files)
  - `8bc4e23` — `Prefix frontend source files with taniya` (16 files)
  - `833f454` — `Prefix all frontend files with ta` (25 files)
- **Earlier Unreported Commits Included in `origin/feature/pc3-structural-foundation` (from `9c99538..e793bd5`):**
  - `e9c86d4` — `Add PC3 structural intelligence foundation`
  - `1b1977d` — `Clarify PC3 virtual environment setup`
  - `2176cfc` — `Add validated synthetic rubble scenario loader`
  - `0abd7d4` — `Generate Trimesh geometry for rubble scenes`
  - `e5e86b1` — `Add OpenSeesPy cantilever solver benchmark`
  - `afae1e7` — `Add OpenSeesPy support removal surrogate`
  - `5eb20d1` — `Analyze all block removals with spring surrogate`
  - `e793bd5` — `Add structural analysis demo dashboard`

---

## 2. Summary of Actual Changes

Against PC 1 `main` (`2521814`), `origin/feature/pc3-structural-foundation` (`833f454`) touches **38 files** (`+4,783 / -10` lines):
1. **Structural Engine (`engines/structural/*` + `data/rubble/scenarios/synthetic_rubble_01.json`):** FastAPI service (`:8002`), Pydantic models, scenario loader, Trimesh geometry converter, OpenSeesPy solver benchmarks, and a 1D vertical linear spring-network block-removal surrogate.
2. **Structural Tests (`tests/test_block_removal.py`, `tests/test_structural_api.py`, `tests/test_structural_simulation.py`):** Pytest suite for PC 3's engine.
3. **Isolated Demo Frontend (`taniya-frontend/*`):** A standalone Vite/React/Three.js demo UI (`e793bd5`) later renamed from `frontend/` to `taniya-frontend/` with `ta-` prefixes on nearly every file (`f31ff3a`, `8bc4e23`, `833f454`).
4. **Root Files:** Added `.venv-pc3/` to `.gitignore` and modified `README.md` Section 9 to document `taniya-frontend/` and `ta-*` paths instead of `frontend/`.

---

## 3. Files Created, Modified, Renamed, or Deleted (vs `main` `2521814`)

- **Modified (2):**
  - `.gitignore` (added `.venv-pc3/`)
  - `README.md` (replaced `frontend/` tree with `taniya-frontend/` + `ta-*` filenames)
- **Added — Structural Engine, Data & Tests (14):**
  - `data/rubble/scenarios/synthetic_rubble_01.json`
  - `engines/structural/__init__.py`, `README.md`, `requirements.txt`, `models.py`, `scene_loader.py`, `geometry.py`, `analysis.py`, `simulation.py`, `block_removal.py`, `api.py`
  - `tests/test_block_removal.py`, `tests/test_structural_api.py`, `tests/test_structural_simulation.py`
- **Added — Duplicate Demo Frontend (22):**
  - `taniya-frontend/package.json`, `ta-package-lock.json`, `ta-index.html`, `ta-vite.config.ts`, `ta-tsconfig.json`, `ta-tsconfig.app.json`, `ta-tsconfig.node.json`, `ta-.gitignore`, `ta-.oxlintrc.json`, `ta-README.md`
  - `taniya-frontend/ta-public/ta-favicon.svg`, `ta-icons.svg`
  - `taniya-frontend/ta-src/ta-main.tsx`, `ta-App.tsx`, `ta-App.css`, `ta-index.css`, `ta-types.ts`, `ta-components/ta-RubbleViewer.tsx`, `ta-services/ta-structuralApi.ts`, `ta-assets/ta-hero.png`, `ta-react.svg`, `ta-vite.svg`

*(Inside commits `f31ff3a..833f454` on PC 3's branch, `frontend/*` was renamed to `taniya-frontend/ta-*`.)*

---

## 4. Frontend Restructuring Assessment

- **Is `frontend` -> `taniya-frontend` necessary?** **No.** PC 1 already owns and implemented the full Rescue OS UI in `frontend/` (Mission Control, Life Detection, Structural Analysis, Rescue Planning, Reports, Three.js 3D viewer, WebSocket `/api/sync`, and PWA offline shell), referenced by `scripts/start_pc1.ps1`, `backend/main.py` (`frontend/dist`), `tests/test_milestone7.py`, `README.md`, and `PC1_ARCHITECTURE.md`.
- **`ta-` Prefix Assessment:** Prefixing config, lock, and ignore files (`ta-.gitignore`, `ta-package-lock.json`, `ta-index.html`, `ta-vite.config.ts`, `ta-tsconfig.json`) creates unnecessary tooling friction (breaking `npm ci`, `.gitignore`, and standard Vite/TS defaults) and leaves two competing frontends in the repository.
- **Recommendation:** Retain `frontend/` as the single canonical Central Rescue OS UI. Remove `taniya-frontend/` and revert the `README.md` repository tree edit, while optionally porting useful PC 3 UI concepts (such as `analyze-removals` parameter controls and 3D block ID sprites) into `frontend/` during Milestone 6.

---

## 5. Build, Lint & Environment Verification (Independently Run)

Tested in an isolated detached Git worktree at `833f454` (`taniya-frontend/`):

| Check | Command | Observed Result |
|---|---|---|
| Clean lockfile install (as committed) | `npm ci` | **FAILED** (`EUSAGE`: `npm ci` requires `package-lock.json`; `ta-package-lock.json` is ignored by npm) |
| Clean install (after copying `ta-package-lock.json` -> `package-lock.json`) | `npm ci --prefer-offline` | **PASSED** (`added 37 packages, found 0 vulnerabilities`) |
| Lint | `npm run lint` (`oxlint`) | **PASSED** (`0 warnings, 0 errors`, 6 files in 26 ms) |
| TypeScript + Production Build | `npm run build` (`tsc -b ta-tsconfig.json && vite build --config ta-vite.config.ts`) | **PASSED** (`built in 542ms`; `writeBundle` hook renames `ta-index.html` -> `dist/index.html`) |
| Production Preview | `npx vite preview --config ta-vite.config.ts --port 4179` | **PASSED** (`HTTP 200` on `/`) |
| PC 3 Python Backend Import (on PC 1 `.venv`, Python `3.14.6`) | `python -c "import engines.structural.api"` | **FAILED** (`ModuleNotFoundError: No module named 'openseespy'`; PC 1 has Python `3.14.6` only, whereas PC 3 requires Python `3.11` + `openseespy==3.7.0.1`) |

---

## 6. npm & Lockfile Assessment

- **Issue:** Renaming `package-lock.json` to `ta-package-lock.json` breaks `npm ci` completely. Also, `ta-package-lock.json` targets different major versions (`react 19.3.1`, `vite 8.4.3`, `three 0.187.0`, `typescript ~7.0.2`, `oxlint`) than PC 1's `frontend/` (`react 19.1.0`, `vite 6.3.5`, `three`, `tailwindcss 4.1.4`, `typescript 5.8.3`).
- **Recommendation:** Do **not** merge `taniya-frontend/` into the integrated application. If `taniya-frontend/` were ever kept temporarily, `ta-package-lock.json` would have to be restored to `package-lock.json` and `ta-.gitignore` to `.gitignore`.

---

## 7. Compatibility Problems

1. **`README.md` Conflict / Violation:** PC 3 modified `README.md` to list `taniya-frontend/` and `ta-*` files. Both the Master Prompt and Project Rules forbid unapproved edits to `README.md`.
2. **Backend-to-Engine API Contract Mismatch (`PC 1` vs `PC 3`):**
   - PC 1 proposed `POST http://<PC3_IP>:8002/analyze` and `POST http://<PC3_IP>:8002/shoring` (`PC1_API_CONTRACTS.md`), while PC 3 implemented `GET /api/structure/scenarios/{scene_id}`, `POST /api/structure/analyze`, `POST /api/structure/analyze-removals`, and `POST /api/structure/shoring`.
   - Field mismatches: PC 3 uses `dimensions_m: [w,d,h]`, `displacement_m`, `is_keystone`, `configurations`, `recommended_configuration_id`, and `caveats`; PC 1 uses `dimensions: {width,height,depth}`, `displacement_cm`, `keystone`, `proposed_locations`, `factor_of_safety`, `load_kg`, `meets_target_fos`, `entry_holes`, `assumptions`, `limitations`.
   - **Solution:** Keep PC 3's `engines/structural/*` untouched and write a clean **adapter/mapper** inside PC 1 (`backend/services/pc3_gateway.py`) during Milestone 6!
3. **Python Version Split:** PC 3 uses Python `3.11` (`openseespy==3.7.0.1`); PC 1 uses Python `3.14.6`. Therefore PC 3 **must run as a separate LAN/local FastAPI process (`:8002`)** rather than being imported directly into PC 1's `backend/main.py` process.
4. **Frontend Proxy Target Mismatch:** `taniya-frontend` proxies `/api` directly to `127.0.0.1:8002`, bypassing PC 1 (`:8000`), SQLite persistence, Mission IDs, Life Detection, and `/api/sync`.

---

## 8. Structural-Engine Deliverable Assessment

| Deliverable | Status | Observed Evidence |
|---|---|---|
| 1. Rubble scene loading / modelling | **Implemented** | `scene_loader.py`, `synthetic_rubble_01.json`, `geometry.py` (`trimesh` box meshes) |
| 2. Concrete defect analysis | **Partially implemented** | `Defect` schema (`LOW`/`MEDIUM`/`HIGH`) downgrades blocks with defects to `AMBER`, but no defect classifier/CODEBRIM model and no material stiffness degradation |
| 3. Keystone identification | **Partially implemented** | `> 0.05 m` threshold in `analysis.py` & `block_removal.py`; uses a 1D vertical linear spring surrogate, not 3D rubble contact/PyBullet |
| 4. Structural displacement analysis | **Partially implemented** | 2D OpenSeesPy elastic beam benchmarks (`simulation.py`) + 1D vertical spring surrogate (`block_removal.py`); excludes 3D contact, friction, rotation, cracking |
| 5. Factor of Safety calculation | **Missing** | `evaluate_shoring` only compares pre-supplied `factor_of_safety >= 2.0`; does not calculate FoS from structural mechanics or `200 kg` load |
| 6. Shoring simulation | **Missing** | No OpenSeesPy shoring prop placement or load-redistribution simulation |
| 7. Structural evaluation tests | **Partially implemented** | 3 pytest files (`test_structural_api.py`, `test_block_removal.py`, `test_structural_simulation.py`) present; **Unverified on PC 1** due to missing Python 3.11 / `openseespy` |
| 8. Structural API / integration interface | **Partially implemented** | Working FastAPI endpoints on `:8002`, but request/response schemas differ from `PC1_API_CONTRACTS.md` |

---

## 9. Merge Conflicts & Remote Divergence

- **File-level merge conflicts against `main` (`2521814`):** **Zero** textual Git merge conflicts (PC 1 has not edited `README.md` or `.gitignore` since `9c99538` except adding entries to `.gitignore`, where `.gitignore` merges cleanly or needs trivial union).
- **Logical/Architectural conflicts:**
  - `origin/main` (`254f7dc`) already merged PR #4 with `taniya-frontend/` and modified `README.md`.
  - `.gitignore` needs both PC 1's rules (`data/subsurface.db*`, `data/uploads/`, `.pytest_cache/`) and PC 3's `.venv-pc3/`.

---

## 10. Recommended Corrections

1. **Preserve** PC 3's `engines/structural/*`, `data/rubble/scenarios/synthetic_rubble_01.json`, `tests/test_*.py`, and `.gitignore` (`.venv-pc3/`).
2. **Remove** `taniya-frontend/` from the integrated `main` branch (or drop it during merge cleanup) so PC 1's `frontend/` remains the single canonical UI.
3. **Revert** `README.md` changes that replaced `frontend/` with `taniya-frontend/`.
4. **Update `PC1_API_CONTRACTS.md` & build `pc3_gateway.py` (Milestone 6):** Adapt PC 1's gateway to call PC 3's `:8002` endpoints (`/health`, `/api/structure/scenarios/{id}`, `/api/structure/analyze-removals`, `/api/structure/shoring`) and translate responses into PC 1's unified `StructureAnalysisResponse`.

---

## 11. Merge Recommendation

**RECOMMENDATION: APPROVE AFTER FIXES**

- **Approve** integrating `engines/structural/*`, `data/rubble/scenarios/*`, `.gitignore` addition, and PC 3's `tests/*`.
- **Reject / Revert** `taniya-frontend/` (`f31ff3a`, `8bc4e23`, `833f454`) and the `README.md` folder-tree edit.
