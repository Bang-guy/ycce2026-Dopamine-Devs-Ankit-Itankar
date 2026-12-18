# PC1_DECISIONS — Architectural & Engineering Decision Log

---

## DEC-001: Keep PC 1 Frontend/Backend Independent of PC 2 & PC 3 Codebases
- **Date:** 2026-12-18
- **Decision:** PC 1 will not author, duplicate, or modify `engines/life_detection/` (PC 2) or `engines/structural/` (PC 3), and will mark `PC1_API_CONTRACTS.md` as **Proposed** until both developers sign off.
- **Reason:** PC 2 and PC 3 are actively building their engines on their own machines and Git branches. Rewriting or pre-guessing their internal code causes merge conflicts and violates 3-PC ownership boundaries.
- **Alternatives Considered:** Building stub Python engines inside `engines/` on PC 1.
- **Consequences:** PC 1 prioritizes Frontend (`frontend/`), SQLite persistence, 3D viewer, and UX against typed schema contracts while engine integration (`Milestone 6`) waits for PC 2 & PC 3 confirmation.

## DEC-002: SQLite in WAL Mode for Local Persistence
- **Date:** 2026-12-18
- **Decision:** Use single-file SQLite (`data/subsurface.db`) with `PRAGMA journal_mode=WAL` and `PRAGMA foreign_keys=ON` via SQLAlchemy 2.x.
- **Reason:** Requires zero external database server, survives power/network drops, fits 16 GB RAM budget effortlessly, and handles concurrent reads from multiple LAN mobile/desktop clients while FastAPI writes mission updates.
- **Alternatives Considered:** PostgreSQL (unnecessary setup overhead across Windows 11 hackathon laptops) or JSON files (weak concurrency and relational integrity).
- **Consequences:** `.db-shm` and `.db-wal` sidecar files must remain in `.gitignore` so runtime state is never committed.

## DEC-003: FastAPI + Pydantic v2 App Factory Pattern
- **Date:** 2026-12-18
- **Decision:** Use `create_app(custom_settings)` factory in `backend/main.py` with centralized Pydantic v2 schemas in `backend/schemas/`.
- **Reason:** Allows isolated `pytest` runs with temporary SQLite databases and configurable LAN URLs (`PC2_BASE_URL`, `PC3_BASE_URL`) without global state collisions.
- **Alternatives Considered:** Global module-level FastAPI singleton without `Settings` injection.
- **Consequences:** Clean test isolation; note that on Windows sandboxed environments, `TestClient` loopback `socketpair` tests require running outside the socket-restricted sandbox.

## DEC-004: Honest Offline & Safety UX Policy
- **Date:** 2026-12-18
- **Decision:** Missing or disconnected PC 2 / PC 3 data must always render as `AMBER` / `UNAVAILABLE` (never `GREEN` / `SAFE`), and the PWA shell must display an explicit server-disconnected banner when `/api/health` or `/api/sync` is unreachable.
- **Reason:** In disaster rescue software, confusing cached UI or missing sensor/structural results with a live "safe" assessment creates severe operational risk.
- **Alternatives Considered:** Silently serving stale cached data or showing default mock `GREEN` blocks on startup.
- **Consequences:** Every UI panel and 3D layer must implement explicit empty/unavailable/disconnected states before engine integration.

## DEC-005: Relative `/api/*` Routing for LAN & Mobile Access
- **Date:** 2026-12-18
- **Decision:** Configure the frontend to call relative `/api/*` and `/api/sync` paths (Vite dev proxy during development; FastAPI static serve or same-origin reverse proxy in production), never hardcoded `http://localhost:8000`.
- **Reason:** Android phones and tablets on local Wi-Fi resolve `localhost` to the phone itself, breaking API calls unless relative origins or dynamic hostnames are used.
- **Alternatives Considered:** Hardcoding PC 1's Wi-Fi IP in frontend `.env` (breaks whenever router DHCP assigns a new IP).
- **Consequences:** Works automatically across any LAN IP assigned by the offline router.

## DEC-006: Python 3.14.6 Environment Awareness
- **Date:** 2026-12-18
- **Decision:** Keep PC 1 dependencies lightweight (`fastapi`, `uvicorn`, `sqlalchemy`, `httpx`, `pytest`, `websockets`) verified on Python `3.14.6`, and defer any optional heavy native packages (`faiss-cpu`, local LLMs) unless hardware/wheel compatibility is confirmed.
- **Reason:** `venv` on PC 1 runs Python `3.14.6`; some C-extension ML/engineering wheels may lag on `3.14`, and heavy local LLMs compete with Vite/browser/3D memory.
- **Alternatives Considered:** Installing `faiss-cpu` and Ollama upfront in Milestone 1.
- **Consequences:** Fast, reliable PC 1 builds; optional RAG will use a lightweight Python TF-IDF/BM25 fallback over local SOPs if `faiss-cpu` or Ollama is unavailable.

## DEC-007: Dual Isolated Python Environments for Single-PC Execution (`.\venv` + `.venv-pc3`)
- **Date:** 2026-12-18
- **Decision:** Run PC 1 Central Rescue OS (`:8000`) and PC 2 Life Detection (`:8001`, `life ditection/service.py`) under `.\venv` (`Python 3.14.6`), while running PC 3 Structural Intelligence (`:8002`, `engines.structural.api:app`) in an isolated Python `3.11.16` `.venv-pc3` with `openseespy==3.7.0.1`, both auto-managed by `ManagedLocalEngine` (`backend/services/local_engine_manager.py`).
- **Reason:** OpenSeesPy requires Python `3.11`, whereas PC 1 and PC 2 dependencies run cleanly on `Python 3.14.6`; keeping `.venv-pc3` isolated avoids dependency conflicts and allows all three services to run on PC 1 alone without turning on PC 2 or PC 3.
- **Alternatives Considered:** Downgrading PC 1 to Python 3.11 globally or running PC 3 without OpenSeesPy.
- **Consequences:** One-command startup (`scripts/start_pc1.ps1` or `uvicorn backend.main:app`) starts all three services cleanly on `127.0.0.1` ports `8000`/`8001`/`8002`.

## DEC-008: Preserve Uncalibrated PC 2 `confidence: null` and `detected: false` Honestly
- **Date:** 2026-12-18
- **Decision:** Update `DetectionResultResponse.confidence` to `Optional[float]` (`number | null` in TypeScript), render `Uncalibrated (N/A)` in `DetectionPage.tsx` when `confidence === null`, and render localized `coordinates` with `detected: false` as an `AMBER` beacon/cloud in `VictimCloudLayer.tsx`.
- **Reason:** PC 2 (`origin/lak`) performs signal processing, GCC-PHAT/TDOA localization, and generator/floodwater decoy rejection without a calibrated human classifier, so coercing `null` into `0%` or `NaN%` or falsely marking signals `detected: true` would violate disaster-safety rules.
- **Alternatives Considered:** Synthesizing a heuristic confidence score inside `pc2_gateway.py`.
- **Consequences:** UI accurately reflects PC 2's physics localization coordinates while clearly communicating uncalibrated probability to rescuers.
