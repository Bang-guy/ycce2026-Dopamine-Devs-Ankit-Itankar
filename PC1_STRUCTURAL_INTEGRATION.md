# PC1_STRUCTURAL_INTEGRATION — Local PC 1 + Structural Engine Architecture

**Goal:** Run the complete SUB-SURFACE application (Frontend, FastAPI Backend, SQLite, 3D Viewer, and Structural Intelligence Engine) on **one computer (PC 1)** with zero dependency on PC 3 being switched on or reachable over LAN.

---

## 1. Local Service Architecture

```text
[Browser / Android PWA on LAN]
          |  http://<PC1_IP>:8000 (REST + WS /api/sync + Static dist/)
          v
[PC 1 Central Backend — backend.main:app on 0.0.0.0:8000]
   ├── SQLite (data/subsurface.db, WAL mode)
   ├── 3D A* Route Planner (backend/services/route_planner.py)
   ├── File Uploads (data/uploads/)
   └── PC3Gateway (backend/services/pc3_gateway.py -> http://127.0.0.1:8002)
          |
          v
[Local Structural Engine — engines.structural.api:app on 127.0.0.1:8002]
   ├── Scene Loader (data/rubble/scenarios/*.json + uploaded scenes [planned])
   ├── 1D Spring Removal Surrogate (OpenSeesPy or NumPy K*u=F fallback) + Defect Multipliers
   ├── Static Equilibrium Shoring & 200 kg FoS Calculator (shoring.py)
   └── Headless PyBullet Rigid-Body Settling Check (pybullet_check.py)
```

---

## 2. Startup Process (Single-PC Local Execution)

### Current Working Command (`scripts/start_pc1.ps1 -WithStructural`)
Launches the structural engine on `127.0.0.1:8002` and Central Rescue OS on `0.0.0.0:8000` with `PC3_MODE=remote` and `PC3_BASE_URL=http://127.0.0.1:8002`.

### Planned Stability Fix (Priority 1)
When `backend/main.py` starts without an external `PC3_BASE_URL` override, `PC 1` should default `PC3_MODE` to `"local"` (or auto-probe/auto-spawn `engines.structural.api` on `127.0.0.1:8002`), so even running `uvicorn backend.main:app` alone brings up a working structural engine without `503 PC3_MODE is not set to 'remote'` errors.

---

## 3. API Gateway & Contracts (`backend/services/pc3_gateway.py`)

### PC 1 Public Endpoints
- `POST /api/structure/analyze` -> `StructureAnalyzeRequest` -> `StructureAnalysisResponse`
- `POST /api/structure/shoring` -> `ShoringRequest` -> `ShoringResponse`
- `GET /api/structure/results?mission_id=...` -> latest persisted SQLite `StructureAnalysisResponse`
- `GET /api/structure/shoring?mission_id=...` -> latest persisted SQLite `ShoringResponse`

### Local Structural Engine Endpoints (`127.0.0.1:8002`)
1. `GET /health` -> `{"status": "ok", "engine": "structural-intelligence", "openseespy_available": bool}`
2. `GET /api/structure/scenarios/{scene_id}` -> returns validated `RubbleScene` (including `entry_holes`)
3. `POST /api/structure/analyze-removals` -> computes per-block removal displacements (`SOLVED` or `NO_LOAD_PATH`) with defect stiffness reductions (`LOW=0.90x`, `MEDIUM=0.75x`, `HIGH=0.50x`)
4. `POST /api/structure/analyze` -> classifies `RED` (`> 0.050 m`), `AMBER` (missing displacement, defects, or no support), and `GREEN` (passes simulation check; never real-world removal approval)
5. `POST /api/structure/shoring` -> computes static equilibrium FoS (`effective_prop_capacity_kn / tributary_demand_kn` under `200 kg` rescuer load)
6. `GET /api/structure/rigid-body-check/{scene_id}` -> headless PyBullet rigid-body contact settling check

### Error, Timeout & Uncertainty Rules
- `ConnectError` / `ConnectTimeout` -> `503 Service Unavailable`
- `ReadTimeout` -> `504 Gateway Timeout`
- Malformed JSON / Pydantic `ValidationError` -> `502 Bad Gateway`
- Missing displacements or `NO_LOAD_PATH` -> preserved as `AMBER` with explicit warning; never promoted to `GREEN` or `SAFE`.

---

## 4. Testing Instructions

```powershell
# 1. PC 1 + Gateway + Structural API/Removal unit tests (33 tests)
.\venv\Scripts\python.exe -m pytest -v tests/test_milestone1.py tests/test_milestone2_uploads.py tests/test_milestone4.py tests/test_milestone7.py tests/test_pc3_gateway.py tests/test_block_removal.py tests/test_structural_api.py

# 2. Frontend TypeScript & production bundle
cd frontend; npm run typecheck; npm run build

# 3. OpenSeesPy-specific benchmark suite (requires Python 3.11 + openseespy)
.\venv\Scripts\python.exe -m pytest -v tests/test_structural_simulation.py
```
