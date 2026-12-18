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
