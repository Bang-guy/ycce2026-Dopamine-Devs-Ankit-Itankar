# PC1_MASTER_PLAN — SUB-SURFACE Central Rescue OS (PC 1)

**Event:** HackKumbh 2026 (18–19 December 2026)  
**Project:** SDG-03 — SUB-SURFACE (Offline-First Disaster Rescue Operating System)  
**Owner:** PC 1 Developer (Central Rescue OS, 16 GB RAM, Windows 11)  
**Team Allocation:** 3 PCs / 3 Developers (PC 1 Central Rescue OS, PC 2 Life Detection Engine, PC 3 Structural Intelligence Engine — **No PC 4**)

---

## 1. Project Objectives

Deliver an offline-first, multi-device local Rescue Command Operating System that runs on a local Wi-Fi LAN without internet connectivity and integrates:
1. Mission Control & multi-device squad coordination (desktop, laptop, Android mobile/tablet PWA).
2. Life Detection results visualization & 3D victim coordinate/uncertainty rendering (sourced from PC 2).
3. Structural stability, RED/AMBER/GREEN block classifications, keystone warnings (`D > 5 cm`), and shoring FoS (`>= 2.0` @ `200 kg`) visualization (sourced from PC 3).
4. Safe 3D rescue access & extraction route planning avoiding `RED` structural zones.
5. Local SQLite persistence, resilient error/disconnect handling, and system-level offline QA reports.

---

## 2. PC 1 Scope & Boundaries

### In Scope (PC 1 Owns)
- **Frontend (`frontend/`):** React + TypeScript + Vite + Tailwind CSS + Three.js 3D viewer + responsive Mobile PWA.
- **Backend (`backend/`):** FastAPI REST + WebSocket (`/api/sync`) server, SQLite persistence (`data/subsurface.db`), file upload validation, PC 2/PC 3 HTTP gateway adapters, 3D safe-route planner, and optional read-only advisory AI/RAG layer.
- **Documentation & Planning (`PC1_*.md`, `docs/`):** Architecture, proposed API contracts, task board, decisions log, setup docs.
- **System-Level QA (`reports/`, `tests/`):** Frontend/backend tests, PC 2/PC 3 API integration tests, offline/Airplane-Mode tests, mobile compatibility tests, `INTEGRATION_TEST_REPORT.md`, `OFFLINE_TEST_REPORT.md`, and final `EVAL_REPORT.md`.

### Out of Scope (Do NOT Touch)
- **PC 2 (`engines/life_detection/`):** Owned exclusively by PC 2 developer. PC 1 will **not** write or rewrite signal filtering, GCC-PHAT, TDOA, or decoy rejection code.
- **PC 3 (`engines/structural/`):** Owned exclusively by PC 3 developer. PC 1 will **not** write or rewrite OpenSeesPy FEA, PyBullet rigid-body physics, or defect classification code.
- **Protected Reference Docs:** `README.md`, `context/project_context.md`, and `AGENTS.md` (if added later) must not be modified without explicit authorization.

---

## 3. Complete Feature List (PC 1)

1. **Mission Control:** Create/list/update missions (`CREATED`, `ACTIVE`, `UNDER_ANALYSIS`, `RESCUE_PLANNING`, `COMPLETED`, `ARCHIVED`), unique IDs (`MISSION_001`), incident metadata, connected device tracking.
2. **Tactical Command Dashboard:** Dark high-contrast UI with Overview, Life Detection, Structural Analysis, Rescue Planning, and Advisory Assistant/Reports views.
3. **3D Rescue Environment (Three.js):** Interactive 3D rubble blocks (`RED`/`AMBER`/`GREEN`), block inspection panel, victim coordinate markers, uncertainty/probability clouds, defect tags, entry holes, shoring placements, and candidate extraction routes.
4. **3D Safe Route Planner:** Grid/voxel `A*` pathfinding from entry holes to victim coordinates, strictly avoiding `RED` zones and marking paths with incomplete geometry as `UNCERTAIN`.
5. **PC 2 & PC 3 Integration Gateways:** Schema-validated REST clients with configurable timeouts, explicit unavailable/disconnected banners, and zero fabricated safety/detection values.
6. **Offline LAN & Mobile PWA:** Local Wi-Fi LAN hosting (`0.0.0.0`), WebSocket live sync (`/api/sync`), installable PWA shell with honest server-connectivity indicators.
7. **Advisory AI & Reports (Optional / Hardware-Gated):** Read-only grounded Q&A over persisted mission records + local SOPs, plus local Mission & Evaluation report export.

---

## 4. Technology Stack

| Layer | Technology | Rationale |
|---|---|---|
| Frontend UI | React + TypeScript + Vite + Tailwind CSS | Fast build, strong typing, responsive mobile/desktop layout |
| 3D Engine | Three.js (`three` / `@react-three/fiber`) | Lightweight hardware-accelerated WebGL primitives |
| Offline Web | `vite-plugin-pwa` (Workbox offline shell) | Local installable Android/tablet experience |
| Backend API | Python 3.14 + FastAPI + Uvicorn + Pydantic v2 | High-speed async REST + WebSocket + strict schema validation |
| Database | SQLite (WAL mode via SQLAlchemy 2.x) | Zero-dependency, single-file local persistence |
| HTTP Client | `httpx` | Async LAN calls with strict timeouts to PC 2 & PC 3 |
| Testing | `pytest` + `httpx`/`TestClient` + Vitest/Playwright or manual mobile QA | Reproducible automated backend/frontend verification |

---

## 5. Module Breakdown

1. `backend/main.py` & `backend/config.py` — App factory, CORS, env config (`PC2_BASE_URL`, `PC3_BASE_URL`).
2. `backend/database/` — SQLite engine (`WAL`, `foreign_keys=ON`) and ORM tables (`missions`, `devices`, `detection_results`, `structural_results`, `rescue_routes`, `uploaded_artifacts`).
3. `backend/schemas/` — Shared Pydantic v2 data contracts.
4. `backend/routes/` & `backend/services/` — Mission Control, Health, Detection Gateway, Structural Gateway, Route Planner, Advisory Assistant, WebSocket Sync.
5. `frontend/src/` — Layout, Mission Manager, Tactical Dashboard, Three.js 3D Viewer, API/WS Client, Mobile PWA views.

---

## 6. Development Phases & Milestones

- **Phase One — Planning & Architecture (Current):** Create `PC1_MASTER_PLAN.md`, `PC1_TASK_BOARD.md`, `PC1_ARCHITECTURE.md`, `PC1_API_CONTRACTS.md`, `PC1_DEVELOPMENT_ROADMAP.md`, `PC1_DECISIONS.md`.
- **Phase Two — Team Coordination:** Share proposed API contracts and integration checklist with PC 2 & PC 3 developers; keep PC 1 independent until engines are confirmed ready.
- **Phase Three — 9-Milestone Execution:**
  1. Milestone 1 — Project Foundation *(Completed in `cfaf7f9` + Phase One docs)*
  2. Milestone 2 — Backend Foundation *(Core completed in `cfaf7f9`; remaining error/sync/routing endpoints next when backend work resumes)*
  3. Milestone 3 — Frontend Foundation *(Immediate implementation priority per lead direction)*
  4. Milestone 4 — Rescue Dashboard
  5. Milestone 5 — 3D Rescue Environment
  6. Milestone 6 — Engine Integration (with PC 2 & PC 3)
  7. Milestone 7 — Offline & Mobile
  8. Milestone 8 — System Testing
  9. Milestone 9 — Final Demonstration

---

## 7. Dependencies, Risks & Completion Criteria

- **External Dependencies:** PC 2 HTTP service (`:8001`) and PC 3 HTTP service (`:8002`) confirming final JSON contracts and LAN IPs; local Wi-Fi router without internet for offline demo.
- **Key Risks:** Python `3.14.6` wheel compatibility on PC 2/PC 3; npm packages must be pre-cached before going offline; Windows 11 firewall blocking LAN ports `8000`/`5173`; schema mismatch across teams; 8–16 GB RAM contention if heavy 3D/LLM workloads run concurrently.
- **Completion Criteria:** All tasks in `PC1_TASK_BOARD.md` verified, automated tests passing, PC 2 & PC 3 live or cleanly handled when disconnected, mobile browser verified over LAN, Airplane Mode startup verified, and `INTEGRATION_TEST_REPORT.md`, `OFFLINE_TEST_REPORT.md`, and `EVAL_REPORT.md` completed with actual observed results.
