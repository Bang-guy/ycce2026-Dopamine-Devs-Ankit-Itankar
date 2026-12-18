
# SUB-SURFACE
### Offline-First Disaster Rescue Operating System

**HackKumbh 2026 | SDG-03: Good Health and Well-being**

> Locate potential survivors. Analyze structural stability. Plan safer rescue operations — even without internet connectivity.

---

## 1. Overview

SUB-SURFACE is an offline-first, multi-device disaster response platform designed to assist rescue teams during earthquakes, building collapses and other structural disasters.

The system combines elastic/acoustic signal processing, 3D localization, computational structural mechanics, rescue path planning and AI-assisted decision support into a unified Rescue Operating System.

It aims to help emergency response teams identify potential life signals beneath debris, understand structural risks before removing rubble, and coordinate rescue operations in zero-connectivity environments.

### Core Objectives

- Detect potential human-generated vibrations beneath collapsed structures.
- Estimate buried signal locations using multi-sensor TDOA-based localization.
- Identify structurally critical blocks (keystones).
- Simulate rubble stability, displacement and residual bearing capacity.
- Evaluate proposed shoring configurations under a 200 kg rescuer load.
- Generate safer entry and evacuation routes.
- Provide a unified 3D tactical interface.
- Support desktop, mobile and tablet devices.
- Operate fully offline using local computing and networking.

---

## 2. Problem Statement

Conventional optical, thermal and radar-based approaches have limitations when dealing with deeply buried survivors beneath wet reinforced concrete and complex rubble.

Additionally, removing an apparently accessible concrete slab may destabilize the remaining structure and cause secondary collapse.

SUB-SURFACE addresses these challenges through two primary engineering modules:

### Part A — Life Detection and Localization

- Multi-channel acoustic, geophone and piezo signal processing.
- Signal filtering and noise reduction.
- GCC-PHAT time-delay estimation.
- TDOA-based 3D localization.
- Human-activity signal classification.
- Rejection of generator and environmental noise decoys.

### Part B — Structural Intelligence and Rescue Planning

- 3D rubble scene reconstruction.
- Concrete defect identification.
- Structural simulation and displacement analysis.
- RED Keystone and GREEN candidate block classification.
- Residual bearing capacity assessment.
- Shoring simulation and Factor of Safety calculation.
- Entry-hole identification and rescue pathfinding.

All results are estimates that require engineering validation before real-world rescue decisions.

---

## 3. System Architecture

SUB-SURFACE follows a distributed, local-first architecture.

Three computers independently process different workloads and communicate through a central application.

```text
                  SUB-SURFACE RESCUE OS
                           |
                  PC 1 - CENTRAL SERVER
                           |
               React + FastAPI + SQLite
                           |
                    RESCUE ORCHESTRATOR
                      /          \
                     /            \
            PC 2 - LIFE        PC 3 - STRUCTURAL
            DETECTION           INTELLIGENCE
                |                    |
           Signal Processing    Structural Mechanics
           GCC-PHAT              OpenSeesPy
           TDOA                  PyBullet
           Classification       Trimesh
                |                    |
                +----------+---------+
                           |
                    UNIFIED RESULTS
                           |
                  3D TACTICAL DASHBOARD
                           |
                   DESKTOP + MOBILE
                           |
                     LOCAL NETWORK
```

### Three Main Engines

| Engine | Responsibility |
|---|---|
| Life Detection Engine | Signal analysis and 3D buried-signal localization |
| Structural Intelligence Engine | Rubble analysis, keystone identification and stability assessment |
| Rescue Command Engine | Mission management, 3D visualization, route planning and squad coordination |

---

## 4. Three-PC Development Architecture

The project is developed and integrated across three Windows 11 computers.

### PC 1 — Central Rescue OS

**RAM: 16 GB**

Responsibilities:
- React and TypeScript frontend.
- FastAPI central backend.
- SQLite database.
- Mission management.
- Integration of engineering engines.
- Three.js 3D visualization.
- Responsive desktop and mobile interface.
- Offline PWA functionality.
- Local network communication.
- AI assistant and RAG integration, subject to hardware availability.

### PC 2 — Life Detection Engine

**RAM: 8 GB**

Responsibilities:
- Multi-channel signal ingestion.
- Waveform preprocessing.
- Bandpass filtering and denoising.
- GCC-PHAT implementation.
- TDOA-based localization.
- Signal classification.
- Generator decoy rejection.
- 3D coordinate estimation.
- Localization evaluation.

### PC 3 — Structural Intelligence Engine

**RAM: 8 GB**

Responsibilities:
- 3D rubble geometry processing.
- Concrete defect classification.
- Structural model creation.
- Keystone removal simulation.
- Displacement calculation.
- Shoring configuration evaluation.
- Factor of Safety verification.
- Residual bearing capacity assessment.

---

## 5. Technology Stack

### Frontend
- React
- TypeScript
- Tailwind CSS
- Three.js
- Progressive Web App (PWA)

### Backend
- Python
- FastAPI
- REST APIs
- WebSockets
- SQLite

### Life Detection and Signal Processing
- NumPy
- SciPy
- ObsPy
- GCC-PHAT
- ESC-50
- UrbanSound8K

### Structural Engineering
- OpenSeesPy
- PyBullet
- Trimesh
- Open3D
- CODEBRIM Dataset

### AI and Generative AI
- Ollama / llama.cpp
- Local Large Language Models
- Retrieval-Augmented Generation (RAG)
- FAISS
- Local document embeddings

### Offline Networking
- Local Wi-Fi LAN
- Local REST communication
- WebSockets
- PWA caching
- Local data synchronization

---

## 6. Offline-First Architecture

Zero-connectivity operation is a mandatory system requirement.

SUB-SURFACE is designed to operate without:
- Cloud-hosted backends.
- Internet-dependent APIs.
- Cloud LLM services.
- External database connections.
- Online authentication services.

### Local Network Architecture

PC 1 acts as the central server.

PC 2 and PC 3 expose their respective processing services.

Mobile devices and tablets connect to the same local Wi-Fi network.

The application remains accessible through the local IP address of PC 1.

Example:

```text
PC 1: 192.168.1.10
PC 2: 192.168.1.11
PC 3: 192.168.1.12

Rescue Dashboard:
http://192.168.1.10:3000
```

These are example addresses and must be configured according to the actual network.

The system supports local processing, mission storage and device communication without internet access.

---

## 7. AI and RAG Integration

SUB-SURFACE includes an optional offline AI assistance layer.

### Local AI Assistant

The assistant helps rescue personnel understand system outputs and retrieve relevant operational information.

Possible capabilities:

- Explain structural simulation results.
- Summarize life-detection outputs.
- Retrieve relevant rescue SOPs.
- Answer questions about mission documentation.
- Generate mission summaries.
- Prepare structured incident reports.

### RAG Architecture

```text
Rescue Manuals + SOPs + Engineering Documents
                       |
                Document Processing
                       |
                Local Embeddings
                       |
                 FAISS Index
                       |
                  Local LLM
                       |
              Contextual AI Assistant
                       |
            Grounded Answers and Reports
```

AI-generated explanations are advisory only.

Life detection, structural classification, displacement and Factor of Safety calculations remain the responsibility of their respective computational engines.

External APIs are optional development or online integrations and are never required for offline operation.

---

## 8. Dashboard and User Experience

The platform follows a simple, mission-focused interface.

### Main Modules

1. **Mission Overview**
   - Active missions.
   - Potential buried signals.
   - Structural risk alerts.
   - Rescue team status.
   - Connectivity status.

2. **Life Detection**
   - Multi-channel waveforms.
   - Signal analysis.
   - 3D estimated coordinates.
   - Confidence and localization error.
   - Decoy rejection results.

3. **Structural Analysis**
   - 3D rubble visualization.
   - Concrete defects.
   - RED / AMBER / GREEN structural classifications.
   - Keystone identification.
   - Displacement analysis.
   - Factor of Safety.

4. **Rescue Planning**
   - Entry-hole identification.
   - Safe candidate routes.
   - Shoring locations.
   - Victim extraction planning.

5. **AI Assistant and Reports**
   - Local RAG assistant.
   - Mission summaries.
   - Engineering explanations.
   - Evaluation reports.

### Device Compatibility

- Windows desktop computers.
- Windows laptops.
- Android smartphones.
- Tablets.

A responsive Progressive Web App provides the common user interface.

Heavy computations are performed by the local server rather than resource-constrained mobile devices.

---

## 9. Repository Structure

```text
SUB-SURFACE/
│
├── taniya-frontend/
│   ├── ta-src/
│   │   ├── ta-assets/
│   │   ├── ta-components/
│   │   └── ta-services/
│   ├── ta-public/
│   ├── ta-index.html
│   ├── ta-vite.config.ts
│   ├── ta-tsconfig.json
│   ├── package.json
│   └── ta-package-lock.json
│
├── backend/
│   ├── main.py
│   ├── routes/
│   ├── services/
│   ├── database/
│   └── schemas/
│
├── engines/
│   ├── life_detection/
│   │   ├── signal_loader.py
│   │   ├── preprocessing.py
│   │   ├── gcc_phat.py
│   │   ├── localization.py
│   │   ├── classifier.py
│   │   └── evaluation.py
│   │
│   └── structural/
│       ├── scene_loader.py
│       ├── defect_detection.py
│       ├── structural_model.py
│       ├── keystone.py
│       ├── shoring.py
│       └── evaluation.py
│
├── ai/
│   ├── rag/
│   ├── documents/
│   └── assistant/
│
├── data/
│   ├── signals/
│   ├── rubble/
│   ├── models/
│   └── test_cases/
│
├── reports/
│   ├── EVAL_REPORT.md
│   └── mission_reports/
│
├── docs/
│   ├── architecture.md
│   ├── api_contracts.md
│   └── setup.md
│
└── README.md
```

---

## 10. API Integration

The engineering modules communicate with the central backend through standardized REST APIs.

### Life Detection Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/detection/analyze` | POST | Process sensor recordings |
| `/api/detection/results` | GET | Retrieve localization results |

### Structural Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/structure/analyze` | POST | Analyze rubble stability |
| `/api/structure/shoring` | POST | Evaluate shoring configurations |

### Rescue OS Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/mission` | GET/POST | Mission management |
| `/api/routes` | POST | Rescue route planning |
| `/api/assistant` | POST | AI assistant |
| `/api/sync` | WebSocket | Local squad synchronization |

All modules follow shared schemas, consistent units, mission identifiers and error-handling conventions.

---

## 11. Datasets and References

The project references the following datasets and technical resources:

| Dataset / Resource | Application |
|---|---|
| ESC-50 | Environmental sound classification |
| UrbanSound8K | Environmental noise analysis |
| CODEBRIM | Concrete defect identification |
| Landslide4Sense | Disaster-related imagery research |
| RescueNet | Post-disaster scene understanding |

Additional synthetic multi-channel seismic/acoustic recordings will be used for controlled localization testing.

Dataset suitability, licensing and actual availability will be verified before integration.

---

## 12. Evaluation Metrics

SUB-SURFACE will be evaluated against the mandatory project requirements.

### Part A — Life Detection

- 3D Euclidean localization error.
- Localization performance across 15 blind multi-sensor cases.
- Signal detection performance at specified SNR levels.
- False-alarm rate on empty-rubble generator decoys.

### Part B — Structural Intelligence

- Keystone identification F1-score.
- Block displacement after removal.
- Residual bearing capacity.
- Shoring simulation results.
- Factor of Safety under a 200 kg rescuer load.

### System-Level Evaluation

- Fully offline execution.
- Local network communication.
- Desktop and mobile compatibility.
- Processing performance.
- Mission synchronization.
- Tactical dashboard usability.

### Required Evaluation Target

- Localization depths: 2–8 metres.
- SNR: -5 to -10 dB.
- Empty-rubble generator decoy false alarms: 0%.
- Keystone threshold: displacement greater than 5 cm.
- Post-shoring FoS: at least 2.0 under the specified load.

Targets are not claimed achievements. Actual measured performance will be documented in `EVAL_REPORT.md`.

---

## 13. Development Roadmap

### Phase 1 — Foundation
- Development environment setup.
- Repository creation.
- API contract definition.
- Local networking configuration.

### Phase 2 — Core Engines
- Life detection implementation.
- Signal processing and localization.
- Structural scene generation.
- Keystone simulation.

### Phase 3 — Engineering Validation
- Decoy rejection.
- Localization testing.
- Shoring simulation.
- FoS evaluation.

### Phase 4 — Application Integration
- Dashboard development.
- API integration.
- 3D visualization.
- Mobile responsiveness.
- Rescue planning.

### Phase 5 — Intelligence Layer
- Offline RAG.
- Local LLM integration, if hardware permits.
- Mission report generation.

### Phase 6 — Final Testing
- Airplane Mode testing.
- Blind input evaluation.
- Multi-device synchronization.
- Final demonstration.

---

## 14. Social Impact and Sustainable Development Goals

SUB-SURFACE supports:

- **SDG 3:** Good Health and Well-being — supporting survivor localization and safer rescue operations.
- **SDG 9:** Industry, Innovation and Infrastructure — applying computational engineering to disaster response.
- **SDG 11:** Sustainable Cities and Communities — supporting disaster resilience.
- **SDG 13:** Climate Action — strengthening preparedness and response capabilities for climate-related disasters.

---

## 15. Important Limitations and Safety

SUB-SURFACE is a research and hackathon prototype.

- Simulated signal detection does not establish real-world survivor detection performance.
- Localization accuracy depends on sensor placement, propagation models and environmental conditions.
- Structural simulation depends on material properties, boundary conditions and model assumptions.
- GREEN classification does not independently authorize removal of a structural block.
- AI-generated recommendations are not engineering certifications.
- Real rescue decisions require qualified structural engineers and trained rescue personnel.

The platform is intended as a decision-support tool, not a replacement for professional rescue judgment.

---

## 16. Project Information

**Project:** SUB-SURFACE  
**Event:** HackKumbh 2026  
**Category:** Software / Social Impact  
**Primary Domain:** Disaster Management and Search & Rescue  
**Development:** Three-PC distributed architecture  
**Execution:** Offline-first / Local Network  
**Target Devices:** Desktop, Laptop, Android and Tablet

---

## 17. Vision

To make intelligent disaster-response technology accessible even in the most disconnected environments.

**Detect. Analyze. Stabilize. Rescue.**

---
