# PC1_TASK_BOARD — Local PC 1 + PC 3 Integration & Audit Fix Board

**Status Legend:** `Completed` | `In Progress` | `Blocked` | `Not Started`  
**Priority Legend:** `Critical` | `High` | `Medium` | `Low`

---

## 1. Completed Baseline (PC 1 + PC 3 Cleanup on `integration/pc3-cleanup`)

| ID | Priority | Description | Dependencies | Status | Acceptance Criteria |
|---|---|---|---|---|---|
| BASE-01 | Critical | FastAPI + SQLite WAL persistence + Mission CRUD + Upload validation + 3D A* Route Planner + Reports | None | Completed | 16 PC 1 + gateway pytest tests pass |
| BASE-02 | Critical | React + TS + Vite + Tailwind Dashboard + Three.js 3D Viewer + PWA offline shell + WS `/api/sync` | BASE-01 | Completed | `tsc --noEmit` & `vite build` pass; zero external CDNs |
| BASE-03 | Critical | Remove `taniya-frontend/`, restore `README.md`, retain `engines/structural/`, add `pc3_gateway.py`, NumPy fallback, defect multipliers, 200 kg FoS, PyBullet check | BASE-01 | Completed | 33 integrated pytest tests + live 2-process E2E pass |

---

## 2. Priority 1 — Stability & Local Engine Startup (Milestone A)

| ID | Priority | Description | Dependencies | Status | Acceptance Criteria |
|---|---|---|---|---|---|
| ENV-01 | Critical | Confirm Python environment choice (`Option A` NumPy fallback in `.\venv` vs `Option B` `uv` Python 3.11 `.venv-pc3` with `openseespy`) | User Approval | Completed | Option B approved and `.venv-pc3` installed (`24/24` OpenSeesPy tests pass) |
| STAB-01 | Critical | Auto-manage or default-connect local structural engine (`127.0.0.1:8002`) from PC 1 startup so `Run PC 3 Analysis` never fails `503 PC3_MODE is not set` | ENV-01 | Completed | Single-command start serves `:8000` + `:8002` reliably; clean error if engine crashes |
| STAB-02 | High | Update `/api/health` and `ConnectionBanner.tsx` so unintegrated PC 2 displays `NOT INTEGRATED` (AMBER) instead of `STANDBY` / `mock reachable: true` | None | Completed | `/api/health` accurately reports PC 2 `not_integrated` |
| STAB-03 | Medium | Eliminate 4 unnecessary `404` network requests in `App.tsx` (`loadMissionData`) when `mission.has_*` flags are false | None | Completed | Selecting a new mission produces zero `404` responses in DevTools |

---

## 3. Priority 2 — Core Functionality Gaps (Milestone B)

| ID | Priority | Description | Dependencies | Status | Acceptance Criteria |
|---|---|---|---|---|---|
| CORE-01 | High | Allow structural analysis to load uploaded `.json` rubble scenes from `data/uploads/` (not only `data/rubble/scenarios/`) | STAB-01 | Completed | Upload custom `.json` rubble file -> run analysis -> blocks render in table & 3D |
| CORE-02 | Medium | Add inline edit for mission `title`, `location`, and `incident_notes` in `OverviewPage.tsx` + `DELETE /api/uploads/{mission_id}/{id}` | None | Completed | Edited notes persist across reload; uploaded artifacts can be deleted |
| CORE-03 | Medium | Add LAN device registration/display details in `OverviewPage.tsx` (`POST /api/mission/{id}/devices`) | None | Completed | Connected tablets/phones register and appear in mission details |

---

## 4. Priority 3 & 4 — 3D Viewer & Usability Fixes (Milestone C)

| ID | Priority | Description | Dependencies | Status | Acceptance Criteria |
|---|---|---|---|---|---|
| UX-01 | High | Fix stale `useState` in `PlanningPage.tsx` (`entryHoleId`, `targetX/Y/Z`) so values auto-sync on mission/structure/detection change | None | Completed | Switching missions updates entry hole & target defaults automatically |
| UX-02 | Medium | Enrich `RescueScene3D.tsx` inspector with block `defects`, `notes`, and ground-to-block shoring prop height | None | Completed | Clicking block displays defects & classification reason |
| UX-03 | Medium | Implement deterministic read-only `/api/assistant` Q&A over persisted SQLite records + SOPs in `ReportsPage.tsx` | None | Completed | Asking *"Why is B01 AMBER?"* cites actual SQLite block reason; refuses unverified safety claims |
| UX-04 | Low | Add lightweight Solver Settings panel (density, contact stiffness, rescuer load `kg`, local DB/engine paths) | STAB-01 | Completed | Custom stiffness/load values propagate to structural analysis & shoring |

---

## 5. Testing, Verification & Merge (Milestone D)

| ID | Priority | Description | Dependencies | Status | Acceptance Criteria |
|---|---|---|---|---|---|
| QA-01 | Critical | Interactive Chrome DevTools audit across all pages, buttons, 3D viewer, and `375x812` mobile viewport (0 console errors) | STAB-01..03, UX-01..02 | Blocked | Live Chrome remote debugging unavailable on host; manual browser verification required via `scripts/start_pc1.ps1` |
| QA-02 | Critical | Full backend + structural + E2E persistence test suite (including custom uploaded scene & mission reload) | CORE-01, STAB-01 | Completed | `19/19` PC 1 pytest + `24/24` `.venv-pc3` OpenSeesPy tests + live E2E pass |
| QA-03 | Critical | Offline & Airplane-Mode verification (`reports/OFFLINE_TEST_REPORT.md` + `reports/INTEGRATION_TEST_REPORT.md`) | QA-01, QA-02 | Completed | Zero-CDN audit, single-port PWA serve, and local E2E documented; physical phone test noted as pending manual run |
| QA-04 | Critical | Final user approval to merge `integration/pc3-cleanup` into `main` (and push) + `reports/EVAL_REPORT.md` | QA-02, QA-03 | Blocked | Explicit user approval obtained |
