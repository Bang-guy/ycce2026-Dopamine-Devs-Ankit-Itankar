# PC1_DEVELOPMENT_ROADMAP — Local Integration & Website Completion

**Current State (`integration/pc3-cleanup` @ `f1bfc8f`):**
Core frontend, FastAPI backend, SQLite persistence, 3D viewer, offline PWA shell, and the initial PC 3 structural engine integration are in place. Remaining work fixes the audit issues uncovered in [PC1_COMPLETE_WEBSITE_AUDIT.md](file:///c:/Users/HP/OneDrive/Desktop/SUB_SURFACE/PC1_COMPLETE_WEBSITE_AUDIT.md) and completes local single-PC stability, testing, and documentation (with **PC 2 Life Detection deferred**).

---

## Milestone A — Environment & Auto-Start Stability *(Priority 1)*
- **Objective:** Ensure PC 1 starts backend + local structural engine (`127.0.0.1:8002`) cleanly without manual flags, and report PC 2 honestly as `NOT INTEGRATED` (never `mock/reachable`).
- **Tasks:** `ENV-01`, `STAB-01`, `STAB-02`, `STAB-03`.
- **Completion Test:** Starting `uvicorn backend.main:app` alone brings up healthy `/api/health` (with local structural reachable, PC 2 marked `NOT INTEGRATED`) and `0` console `404`s when selecting a fresh mission.

## Milestone B — Core Structural & Upload Integration Fixes *(Priority 2)*
- **Objective:** Allow uploaded custom `.json` rubble scenes (`ArtifactUploadPanel`) to be analyzed by the local structural engine, and allow editing mission metadata + deleting uploaded artifacts.
- **Tasks:** `CORE-01`, `CORE-02`, `CORE-03`.
- **Completion Test:** Upload a custom `.json` rubble scene -> run structural analysis on it -> verify custom blocks persist in SQLite and render in 3D.

## Milestone C — 3D Viewer & Usability Fixes *(Priority 3 & 4)*
- **Objective:** Fix stale `PlanningPage` state on mission switches, enrich 3D inspector with defects/notes & realistic shoring prop geometry, add lightweight Solver Settings & grounded read-only Advisory Q&A (or clean tab naming).
- **Tasks:** `UX-01`, `UX-02`, `UX-03`, `UX-04`.
- **Completion Test:** Switch missions in Planning & 3D views -> state resets cleanly; inspect block in 3D -> shows defects & reason; run live Chrome desktop + `375x812` mobile inspection with 0 console errors.

## Milestone D — Complete Offline & End-to-End Verification *(Milestone 8)*
- **Objective:** Execute full backend, structural, frontend, Chrome browser, mobile LAN, and Airplane-Mode verification checklists and record honest results.
- **Tasks:** `QA-01`, `QA-02`, `QA-03`, `QA-04`.
- **Completion Test:** `reports/INTEGRATION_TEST_REPORT.md` and `reports/OFFLINE_TEST_REPORT.md` completed with observed results; final `main` merge approved by user.
