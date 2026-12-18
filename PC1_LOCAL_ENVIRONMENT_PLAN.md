# PC1_LOCAL_ENVIRONMENT_PLAN — Running Everything Locally on PC 1

**Target Machine:** PC 1 (Windows 11, 16 GB RAM, `C:` drive has ~18.9 GB free space: `20,269,944,832` bytes free)

---

## 1. Current Observed Environment on PC 1

- **Installed Python Interpreters (`py -0p`):**
  - Python `3.14` (`C:\Python314\python.exe`) — **only global interpreter installed**
  - Python `3.11`: **Not installed**
- **Available Toolchain:**
  - `uv` (`C:\Users\HP\.local\bin\uv.exe`) — installed
  - Node.js `v24.18.0`, npm `12.2.2` — installed
- **Existing Virtual Environment (`.\venv`, Python `3.14.6`):**
  - Already installed: `fastapi 0.168.3`, `uvicorn 0.58.0`, `pydantic 2.14.4`, `SQLAlchemy 2.1.10`, `httpx 0.29.0`, `websockets 17.4`, `pytest 9.2.0`, `python-multipart`, `numpy 2.5.5`, `scipy 1.18.1`, `obspy 1.5.2`, `scikit-learn 1.10.0`, `pybullet 3.2.7`, `trimesh 5.2.5`, `matplotlib 3.11.2`, `pillow 13.0.0`.
  - **Missing on Python 3.14.6:** `openseespy==3.7.0.1` (upstream wheel is built for Python 3.11, not 3.14).

---

## 2. Compatibility Analysis

| Component | Required Packages | Python 3.14.6 Status (`.\venv`) | Python 3.11 Isolated Env (`uv` `.venv-pc3`) |
|---|---|---|---|
| **PC 1 Backend (`backend/`)** | `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `httpx`, `websockets` | **Works natively** | Not needed |
| **PC 1 Frontend (`frontend/`)** | Node `v24.18`, Vite `6.4.6`, React `19.1`, Three.js | **Works natively** (`dist/` built) | Not needed |
| **Structural Engine (`engines/structural/`)** | `fastapi`, `pydantic`, `trimesh`, `numpy`, `pybullet` | **Works natively** via NumPy linear spring fallback (`33/33` tests pass!) | Required **only** if full `openseespy` C-extension beam solver (`test_structural_simulation.py` 2 benchmark tests) is needed |

---

## 3. Recommended Local Architecture (Two Options)

### Option A — Recommended Lightweight Setup (Zero New Installs Needed Now)
- Run both `backend.main:app` (`:8000`) and `engines.structural.api:app` (`:8002`) from the existing `.\venv` (`Python 3.14.6`), where `numpy`, `trimesh`, `pybullet`, `fastapi`, `pydantic`, and `uvicorn` are **already installed**.
- **Pros:** Zero network downloads, zero extra disk usage, works offline immediately (`33` pytest tests pass, live 2-process HTTP E2E verified).
- **Tradeoff:** Uses the exact NumPy matrix solver (`K * u = F`) instead of `openseespy` for the 1D vertical spring-network surrogate; the 2 OpenSeesPy-specific 2D cantilever/midspan verification tests in `test_structural_simulation.py` remain unrunnable without Python 3.11 + `openseespy`.

### Option B — Optional Isolated Python 3.11 `.venv-pc3` via `uv` (Only If OpenSeesPy Native Binary Is Required)
If you want the actual `openseespy==3.7.0.1` binary running on PC 1 alongside `.\venv`:
1. Disk cost: ~450–600 MB on `C:` (well within 18.9 GB free).
2. RAM cost: ~120–180 MB per Uvicorn worker (well within 16 GB RAM).
3. Exact commands (requires internet **once** while online, then 100% offline afterward):
   ```powershell
   uv python install 3.11
   uv venv .venv-pc3 --python 3.11
   uv pip install --python .\.venv-pc3\Scripts\python.exe -r .\engines\structural\requirements.txt pybullet
   ```
4. Startup uses `.\.venv-pc3\Scripts\python.exe` for `:8002` and `.\venv\Scripts\python.exe` for `:8000`.

> **Completed Choice — Option B:** Approved and installed (`cpython-3.11.16` + `.venv-pc3` with `openseespy==3.7.0.1`, `trimesh`, `fastapi`, `uvicorn`, `pydantic`, `pytest`, `httpx`; `24/24` structural tests pass). Note: `pybullet` failed/timed out compiling from source on Python 3.11 and was kept optional in `pybullet_check.py` (pre-installed in `.\venv`).
