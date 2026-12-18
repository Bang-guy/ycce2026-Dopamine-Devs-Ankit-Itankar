# PC1_ARCHITECTURE — SUB-SURFACE Central Rescue OS

## 1. Overall System Architecture (3-PC Offline LAN)

SUB-SURFACE runs entirely over a local Wi-Fi LAN with zero cloud dependencies. PC 1 acts as the single authoritative entry point for rescue operators (desktop, laptop, Android mobile/tablet) and orchestrates computation requests to PC 2 and PC 3.

```mermaid
flowchart LR
    subgraph Clients["Local Wi-Fi LAN Clients (Zero Internet)"]
        Desk["Desktop Browser (PC 1)"]
        Mob["Android Mobile / Tablet PWA"]
    end

    subgraph PC1["PC 1 — Central Rescue OS (16 GB RAM, Port 8000 / 5173)"]
        FE["React + TS + Vite + Three.js"]
        API["FastAPI REST + WebSocket (/api/sync)"]
        Plan["3D Voxel A* Route Planner"]
        RAG["Optional Advisory RAG (Read-Only)"]
        DB["SQLite (WAL Mode) + Local Uploads"]
    end

    subgraph Engines["Compute Nodes on LAN"]
        PC2["PC 2 — Life Detection Engine (8 GB RAM, Port 8001)"]
        PC3["PC 3 — Structural Intelligence Engine (8 GB RAM, Port 8002)"]
    end

    Desk -->|"HTTP / WS"| FE
    Mob -->|"HTTP / WS"| FE
    FE -->|"REST /api/* + WS /api/sync"| API
    API --> DB
    API --> Plan
    API --> RAG
    API -->|"POST /analyze (Proposed)"| PC2
    API -->|"POST /analyze, /shoring (Proposed)"| PC3
```

---

## 2. Frontend Architecture (`frontend/`)

- **Framework:** React 18+ with TypeScript, Vite, and Tailwind CSS.
- **State & Sync:**
  - `services/api.ts`: Centralized REST client reading relative `/api/*` (proxied in dev or served from PC 1 origin in production) so LAN clients never hardcode `localhost`.
  - `services/ws.ts`: Auto-reconnecting WebSocket client on `/api/sync` with exponential backoff and visible connection state (`CONNECTED | RECONNECTING | DISCONNECTED`).
- **Views (Main Navigation):**
  1. **Overview:** Mission selector/creator, lifecycle status, device presence, active alerts, and PC 1 / PC 2 / PC 3 connectivity badges.
  2. **Life Detection:** Waveform upload trigger, victim coordinate summary, confidence, SNR, decoy rejection status, and uncertainty display.
  3. **Structural Analysis:** Block table (`RED`/`AMBER`/`GREEN`), keystone indicator (`displacement_cm > 5.0`), shoring FoS (`>= 2.0` @ `200 kg`), assumptions/limitations.
  4. **Rescue Planning:** Entry hole selection, 3D safe-route generation, risk & clearance summary.
  5. **3D Rescue Environment (Three.js):** Synchronized interactive 3D viewport showing rubble blocks, defect tags, victim probability cloud, entry holes, shoring props, and extraction routes.
  6. **Reports & Advisory Assistant:** Local report export and read-only explanation panel.
- **Safety UX Rule:** Missing or unverified engine outputs always render as `AMBER / UNAVAILABLE`—never as `GREEN / SAFE`.

---

## 3. Backend Architecture (`backend/`)

- **Modular Layers:**
  - `backend/main.py`: FastAPI `create_app(custom_settings)` factory, CORS for local LAN origins, lifespan cleanup, global exception handlers.
  - `backend/routes/`: Thin HTTP/WebSocket controllers (`health`, `missions`, `detection`, `structural`, `routing`, `uploads`, `assistant`, `sync`).
  - `backend/services/`: Business logic (`mission_service`, `pc2_gateway`, `pc3_gateway`, `route_planner`, `upload_service`, `ws_manager`).
  - `backend/schemas/`: Shared Pydantic v2 validation models.
  - `backend/database/`: SQLite engine (`WAL` + `PRAGMA foreign_keys=ON`) and ORM models.

---

## 4. Database Schema (SQLite)

```mermaid
erDiagram
    MISSIONS ||--o{ DEVICES : tracks
    MISSIONS ||--o{ DETECTION_RESULTS : stores
    MISSIONS ||--o{ STRUCTURAL_RESULTS : stores
    MISSIONS ||--o{ RESCUE_ROUTES : stores
    MISSIONS ||--o{ UPLOADED_ARTIFACTS : stores

    MISSIONS {
        int id PK
        string mission_id UK
        string title
        string location
        text incident_notes
        string status
        text metadata_json
        datetime created_at
        datetime updated_at
    }
    DEVICES {
        int id PK
        string mission_id FK
        string device_id
        string device_name
        string platform
        string status
        datetime last_seen
    }
    DETECTION_RESULTS {
        int id PK
        string mission_id FK
        bool detected
        string source_mode
        bool synthetic_data
        text payload_json
        datetime created_at
    }
    STRUCTURAL_RESULTS {
        int id PK
        string mission_id FK
        string source_mode
        bool synthetic_data
        text payload_json
        text shoring_json
        datetime created_at
    }
    RESCUE_ROUTES {
        int id PK
        string mission_id FK
        text payload_json
        datetime created_at
    }
    UPLOADED_ARTIFACTS {
        int id PK
        string mission_id FK
        string artifact_type
        string filename
        string stored_path
        int size_bytes
        string sha256
        datetime created_at
    }
```

---

## 5. Integration with PC 2 & PC 3

- **Strict Boundaries:** PC 1 never reimplements signal processing (`PC 2`) or structural FEA/rigid-body mechanics (`PC 3`).
- **Gateway Pattern:**
  - PC 1 sends validated JSON requests over LAN HTTP to `PC2_BASE_URL` and `PC3_BASE_URL` with explicit timeouts (`ENGINE_TIMEOUT_SEC`).
  - Incoming responses are strictly validated against PC 1 Pydantic schemas before persistence or display.
  - If PC 2 or PC 3 returns malformed data or is offline, PC 1 logs the error, preserves prior SQLite records, returns an explicit error/degraded status (`502` / `503` or `source_mode: "cached"` when explicitly reading historical records), and notifies connected UI clients.
  - **No Fabricated Fallbacks:** Live operational runs never substitute fake safety/detection results when an engine disconnects.

---

## 6. Offline Communication, Mobile Access & Error Handling

```mermaid
sequenceDiagram
    participant Op as "Operator (Desktop / Android PWA)"
    participant PC1 as "PC 1 Backend (FastAPI + SQLite)"
    participant PC2 as "PC 2 (Life Detection)"
    participant PC3 as "PC 3 (Structural Engine)"

    Op->>PC1: "POST /api/detection/analyze"
    PC1->>PC2: "POST /analyze (LAN HTTP)"
    alt PC 2 Reachable
        PC2-->>PC1: "200 OK (coordinates, confidence, decoy_rejected)"
        PC1->>PC1: "Validate & persist to SQLite"
        PC1-->>Op: "200 OK + WS broadcast detection_updated"
    else PC 2 Offline / Timeout
        PC1-->>Op: "503 Service Unavailable (PC 2 offline; prior cached data untouched)"
    end

    Op->>PC1: "POST /api/structure/analyze"
    PC1->>PC3: "POST /analyze (LAN HTTP)"
    PC3-->>PC1: "200 OK (RED/AMBER/GREEN blocks, keystones)"
    PC1->>PC1: "Validate, persist, run 3D A* route check"
    PC1-->>Op: "200 OK + WS broadcast structure_updated"
```

- **Mobile Access:** Android/tablet browsers connect to `http://<PC1_LAN_IP>:5173` (dev) or `:8000` (static build). All CSS, JS, and fonts are bundled locally (`0` external CDNs).
- **PWA Offline Honesty:** Service worker caches only the application shell. Whenever `/api/health` fails or `/api/sync` closes, a persistent red banner states **Server Disconnected — Live Computation & Sync Unavailable**.
- **Error Handling:** Standardized JSON error responses include `error_code`, `detail`, `source`, and `timestamp` so operators see actionable diagnostics (e.g., *"PC 3 Structural Engine unreachable at 192.168.1.12:8002"*).
