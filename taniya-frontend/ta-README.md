# SUB-SURFACE structural demo

This React dashboard loads the synthetic rubble scenario from the PC 3 FastAPI
service, renders its blocks with Three.js, and submits all-block-removal analyses.
The simulation and its assumptions are synthetic and are not for real rescue decisions.

## Run locally

Start the PC 3 API from the repository root:

```powershell
.\.venv-pc3\Scripts\python.exe -m uvicorn engines.structural.api:app --host 0.0.0.0 --port 8002
```

In another PowerShell window:

```powershell
Set-Location .\taniya-frontend
npm install
$env:VITE_STRUCTURAL_API_TARGET = "http://127.0.0.1:8002"
npm run dev
```

Open the Vite URL shown in the terminal. The Vite development server proxies API
requests, so the browser does not need direct cross-origin access to FastAPI.

For a separate PC 3 machine, set `VITE_STRUCTURAL_API_TARGET` to that PC's LAN URL,
for example `http://192.168.1.12:8002`, before starting Vite. Ensure both PCs are on
the same trusted local network and the API port is reachable.
