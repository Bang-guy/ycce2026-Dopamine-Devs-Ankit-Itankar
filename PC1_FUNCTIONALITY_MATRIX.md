# PC1_FUNCTIONALITY_MATRIX — Feature & Control Status (Post-Milestones A–D)

| Feature | Current Status | Problem | Required Fix | Test |
|---|---|---|---|---|
| **Single-command PC 1 + Structural startup** | **WORKING** | None (`LocalStructuralManager` auto-starts `.venv-pc3` on `:8002`). | Completed in Milestone A (`STAB-01`). | `PC1_HEALTH:ok PC2:not_integrated PC3:local:True OPENSEES:True` |
| **Mission CRUD, Edit & SQLite Persistence** | **WORKING** | None (create, status, title/location/notes edit, delete all wired). | Completed in Milestone B (`CORE-02`). | `E2E_ALL_PASSED` + `test_milestone1.py` |
| **Mission Switching / Initial GET 404s** | **WORKING** | None (`loadMissionData` gates on `mission.has_*` flags). | Completed in Milestone A (`STAB-03`). | Verified in `App.tsx` |
| **Structural Analysis (`synthetic_rubble_01`)** | **WORKING** | Runs OpenSeesPy 1D spring surrogate + defect multipliers (`0.90/0.75/0.50`). | Completed (`BASE-03` + `ENV-01`). | `24 passed` in `.venv-pc3` + E2E |
| **Uploaded Custom Rubble Scene Analysis** | **WORKING** | Supports uploaded `.json` rubble scenes via `artifact_id` (`.obj`/`.ply`/`.stl`/`.glb` are stored/hashed only, not meshed into blocks). | Completed for `.json` in Milestone B (`CORE-01`). | `test_custom_uploaded_json_scene_analysis_and_delete` passed |
| **Shoring & 200 kg FoS Calculation** | **WORKING (1D Equilibrium)** | Uses tributary dead load + `200 kg` live load + defect multiplier vs prop `capacity_kn`; excludes 3D FEA contact. | Caveats explicitly displayed in UI & reports. | `FoS: 3.729` (`meets_target_fos: true`) |
| **3D Rubble Viewer (Three.js)** | **WORKING (Visually Unverified in Chrome)** | Inspector shows defects/keystone/notes; shoring props anchored to `z=0`; live Chrome WebGL session pending host remote debugging. | Run manual Chrome/mobile visual check (`QA-01`). | `tsc --noEmit` & `vite build` pass |
| **Rescue Path Planning (`3D A*`)** | **WORKING** | `PlanningPage` state now syncs on mission/structure/detection switches. | Completed in Milestone C (`UX-01`). | `RouteLen: 4.868` (`UNCERTAIN` when `AMBER` exists) |
| **Uploaded Artifact Management** | **WORKING** | Upload, list, SHA-256, and delete implemented. | Completed in Milestone B (`CORE-02`). | `test_milestone2_uploads.py` + `test_milestone_bc.py` |
| **Grounded Advisory AI Q&A (`/api/assistant`)** | **WORKING** | Deterministic read-only SQLite + local SOP retrieval implemented. | Completed in Milestone C (`UX-03`). | Tested for `B01 AMBER` & missing PC 2 data |
| **Settings / Solver Parameters UI** | **WORKING** | Configurable density, stiffness, gravity, rescuer load + system diagnostics. | Completed in Milestone C (`UX-04`). | `SettingsPage.tsx` built & wired |
| **Life Detection (PC 2)** | **NOT INTEGRATED** | PC 2 code not submitted yet; UI/health honestly show `NOT INTEGRATED`. | Integrate when PC 2 delivers engine/API. | `test_health_reports_pc2_not_integrated_honestly` |
| **Offline PWA & Zero-CDN Assets** | **WORKING (Field Phone Check Pending)** | `0` external CDN URLs; `/sw.js` & `/manifest.webmanifest` serve `200 OK`; physical Android Airplane-Mode test pending. | Execute manual Android Wi-Fi Airplane-Mode test (`docs/demo_runbook.md`). | `test_frontend_dist_has_zero_external_cdn_links` |
