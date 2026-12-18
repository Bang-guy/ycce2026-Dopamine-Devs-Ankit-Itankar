# EVAL_REPORT — SUB-SURFACE System Evaluation Report (Current Baseline)

**Date:** 2026-12-18  
**Scope:** PC 1 Central Rescue OS + Integrated Structural Intelligence Engine (`integration/pc3-cleanup`)  
**Status Note:** **PC 2 (Life Detection Engine) is NOT integrated yet.** Synthetic test data is clearly labeled and never presented as real-world validation.

---

## 1. Part A — Life Detection Engine (PC 2)
- **Status:** **NOT INTEGRATED**
- **Targets (Pending PC 2 Submission):** 15 blind multi-sensor test cases, 2–8 m depth, -5 to -10 dB SNR, 0% empty-rubble generator decoy false alarms.
- **Observed Performance:** N/A (PC 1 displays `AMBER / NOT INTEGRATED` and preserves `.csv`/`.wav`/`.json` uploads for future ingestion).

---

## 2. Part B — Structural Intelligence Engine (Local PC 1 `.venv-pc3` + OpenSeesPy)
- **Implemented & Verified:**
  - Validated rubble scene loading (`synthetic_rubble_01.json` + custom uploaded `.json` scenes) and `trimesh` geometry generation.
  - 1D vertical linear spring-network removal surrogate solved via **OpenSeesPy `3.7.0.1`** (`24/24` structural unit/API/benchmark tests passing in `.venv-pc3`, plus NumPy matrix fallback).
  - Concrete defect stiffness/capacity reduction multipliers (`LOW=0.90x`, `MEDIUM=0.75x`, `HIGH=0.50x`).
  - Keystone threshold (`displacement > 0.050 m` / `5.0 cm` -> `RED`); missing displacements and `NO_LOAD_PATH` cases strictly preserved as `AMBER` (`B01` on `synthetic_rubble_01`).
  - Static equilibrium shoring Factor of Safety under `200 kg` rescuer load (`80 kN` prop on `B04` computed `FoS = 3.729 >= 2.0` -> `meets_target_fos: true`).
  - Headless PyBullet rigid-body settling check available when running under `.\venv` (`pybullet 3.2.7`).
- **Known Engineering Limitations:**
  - 1D vertical spring surrogate excludes 3D block contact friction, rotation, compression-only contact, and nonlinear concrete cracking.
  - Real-world keystone identification F1 against physical rubble collapse tests has **not** been measured; all scenes are synthetic prototypes.

---

## 3. System-Level Engineering (PC 1)
- **Verified:** Single-command standalone PC 1 startup (`scripts/start_pc1.ps1` / `uvicorn backend.main:app`), SQLite WAL persistence, validated uploads/delete, 3D voxel `A*` route planner (`ROUTE_001` = `4.868 m` on `synthetic_rubble_01`, marked `UNCERTAIN` when `AMBER` geometry exists), Three.js 3D viewer, WebSocket `/api/sync`, grounded `/api/assistant`, and zero external CDN assets (`19/19` PC 1 pytest tests + `tsc --noEmit && vite build`).
- **Pending:** Live Chrome visual verification, physical Android LAN/Airplane-Mode check, and PC 2 integration.
