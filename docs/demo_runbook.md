# SUB-SURFACE — Offline Demo Runbook (PC 1 Standalone)

## 1. Pre-Demo Preparation (Before Switching to Offline / Airplane Mode)
1. Ensure `.venv` (Python `3.14.6`), `.venv-pc3` (Python `3.11.16` + `openseespy`), and `frontend/dist/` are built (`cd frontend; npm run build`).
2. Verify firewall rule allows TCP `8000` on Private Wi-Fi networks (`docs/setup.md`).
3. Find PC 1's Wi-Fi IP with `ipconfig` (e.g., `192.168.1.10`).

## 2. One-Command Startup on PC 1 (No Internet, No PC 3 Needed)
```powershell
.\scripts\start_pc1.ps1
```
PC 1 starts Central Rescue OS on `0.0.0.0:8000` and automatically spawns the OpenSeesPy Structural Engine on `127.0.0.1:8002`.

## 3. Live Demonstration Flow
1. **System Status:** Open `http://127.0.0.1:8000` (and `http://<PC1_LAN_IP>:8000` on Android phone/tablet). Confirm `PC 1 CENTRAL OS: ONLINE (LAN)`, `SQLite: READY`, `Structural: LOCAL (:8002)`, `LAN Sync: CONNECTED`, and `PC 2 (Life): NOT INTEGRATED`.
2. **Mission Control (`Overview & Missions`):** Create a mission (e.g., *"Sector 4 Collapse"*), edit incident notes, switch status to `ACTIVE`, and register the Android tablet under **Squad Devices**.
3. **Structural Intelligence & 3D (`Structural & 3D`):**
   - Select `Built-in: synthetic_rubble_01` (or upload a custom `.json` scene) and click **Run Structural Analysis**.
   - Inspect the `RED`/`AMBER`/`GREEN` table and click blocks in the **Three.js 3D Viewer** to inspect displacement, defects, and `NO_LOAD_PATH` warnings on `B01`.
   - Enter `80` kN Prop Capacity and click **Evaluate Shoring** to compute `FoS = 3.729 (>= 2.0)` under the `200 kg` rescuer load.
4. **Safe Rescue Planning (`Rescue Planning`):** Select Entry Hole `E1`, keep/enter target coordinates, click **Compute Candidate Route**, and inspect the 3D `A*` route avoiding unsafe zones.
5. **Advisory Q&A & Report Export (`Advisory & Reports`):** Click quick prompt *"Why is B01 AMBER?"* to show grounded SQLite citations, then click **Export .md** / **Export .json**.
6. **Offline Disconnection Test:** Stop PC 1 (`Ctrl+C`) and verify the UI displays **DISCONNECTED** rather than pretending cached screens are live computation.
