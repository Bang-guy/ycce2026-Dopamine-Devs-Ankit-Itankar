# SUB-SURFACE — Offline LAN & Mobile Setup Guide (PC 1)

## 1. Prerequisites (Pre-installed Before Going Offline)
- Python virtual environment (`.\venv`) with FastAPI, Uvicorn, SQLAlchemy, Pydantic, httpx, websockets, pytest.
- Built frontend static bundle (`frontend/dist/` created via `cd frontend; npm run build`).

---

## 2. Single-Port Offline LAN Startup (Recommended for Demo & Mobile)

When `frontend/dist/` is built, FastAPI serves **both** the React/Three.js PWA and `/api/*` + `/api/sync` on port **`8000`**:

```powershell
.\scripts\start_pc1.ps1
```

Or manually:
```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Find PC 1's Local Wi-Fi IP Address
```powershell
ipconfig
```
Look for your Wi-Fi adapter's `IPv4 Address` (for example, `192.168.1.10`).

- **PC 1 Browser:** `http://127.0.0.1:8000`
- **Android / Tablet Browser (same Wi-Fi router, internet unplugged):** `http://192.168.1.10:8000`

---

## 3. Windows 11 Firewall Configuration (One-Time Admin Step)

If mobile devices or PC 2/PC 3 cannot reach PC 1 over Wi-Fi, allow TCP port `8000` on Private networks in an elevated PowerShell prompt:

```powershell
New-NetFirewallRule -DisplayName "SUB-SURFACE PC1 Central OS (8000)" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow -Profile Private
```

---

## 4. Connecting PC 2 and PC 3 (When Ready in Milestone 6)

Set environment variables before starting PC 1:
```powershell
$env:PC2_MODE = "remote"
$env:PC2_BASE_URL = "http://192.168.1.11:8001"
$env:PC3_MODE = "remote"
$env:PC3_BASE_URL = "http://192.168.1.12:8002"
.\scripts\start_pc1.ps1
```

---

## 5. Offline & Airplane Mode Verification Checklist
1. Disconnect PC 1 from internet / unplug router WAN cable.
2. Start PC 1 server with `.\scripts\start_pc1.ps1`.
3. Open `http://<PC1_IP>:8000` on Android phone/tablet connected to the same local Wi-Fi.
4. Create a mission on PC 1 and verify it appears automatically on the mobile screen via WebSocket `/api/sync`.
5. Stop PC 1 server and verify the UI immediately displays **PC 1 CENTRAL OS: DISCONNECTED** (never pretending cached UI is live computation).
