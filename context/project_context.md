# SUB-SURFACE — COMPLETE PROJECT CONTEXT
## Master Development Blueprint for AI Coding Agents

**Event:** HackKumbh 2026  
**Dates:** 18–19 December 2026  
**Category:** Software / Social Impact  
**Primary Domain:** Disaster Management, Golden-Hour Search & Rescue and Structural Stability Engineering  
**Project:** SDG-03 — SUB-SURFACE  
**Development Model:** Three-PC Distributed Development  
**Execution Requirement:** 100% Offline / Airplane Mode / Local Network  
**Target Platforms:** Windows Desktop, Laptop, Android Mobile and Tablet

---

# 1. PROJECT IDENTITY AND VISION

## 1.1 What is SUB-SURFACE?

SUB-SURFACE is an offline-first, intelligent disaster-response and rescue operating system designed to assist emergency response teams during earthquakes, building collapses and other structural disasters.

The system combines:

1. Elastic and acoustic signal processing.
2. Multi-sensor 3D buried-signal localization.
3. Computational structural mechanics.
4. Keystone identification and collapse simulation.
5. Structural bearing-capacity and shoring assessment.
6. 3D rescue path planning.
7. Offline multi-device communication.
8. AI-assisted operational intelligence.

The objective is to develop a unified rescue platform that helps emergency responders understand what may be happening underneath collapsed structures before attempting physical intervention.

## 1.2 Core Philosophy

SUB-SURFACE follows four principles:

**DETECT:** Identify potential human-generated vibration signals beneath debris.

**ANALYZE:** Understand the geometry, structural condition and stability of collapsed materials.

**STABILIZE:** Identify critical structural components and evaluate proposed shoring configurations.

**RESCUE:** Help teams plan safer entry, extraction and evacuation operations.

## 1.3 Product Vision

SUB-SURFACE must not become just another dashboard displaying charts and cards.

It should function as a complete local rescue command environment.

The application should allow a rescue commander to:

- Create and manage disaster missions.
- Import sensor recordings.
- Analyze potential buried-life signals.
- View estimated victim coordinates in 3D.
- Load and inspect collapsed-rubble scenes.
- Analyze structural stability.
- Identify critical blocks.
- Simulate removal and shoring scenarios.
- View rescue routes and entry points.
- Coordinate multiple rescue devices.
- Consult a local AI assistant.
- Generate mission and evaluation reports.

---

# 2. ORIGINAL PROBLEM STATEMENT

The challenge requires an offline-first rescue platform that can:

### Part A — Life Localization

Process multi-channel geophone, piezoelectric and acoustic waveforms containing realistic propagation effects through concrete, mud, floodwater and generator noise.

The system should:

- Detect potential buried human-generated signals.
- Reject empty-rubble generator decoys.
- Estimate source coordinates using 3D TDOA/seismic triangulation.
- Calculate localization error.
- Operate across specified depth and low-SNR test cases.

### Part B — Structural Intelligence

Reconstruct or load a 3D collapsed-rubble scene.

The system should:

- Identify concrete defects.
- Downgrade material properties based on justified defect assumptions.
- Simulate structural behavior.
- Identify keystones.
- Classify structurally critical and candidate blocks.
- Calculate residual bearing capacity.
- Evaluate shoring configurations.
- Verify the specified Factor of Safety.
- Support safe candidate extraction routing.

### System-Level Requirements

- Fully offline execution.
- No required cloud services.
- Local multi-device networking.
- Mobile compatibility.
- Unified 3D tactical interface.
- Evaluation report generated locally.

IMPORTANT: The project requirements are evaluation targets, not already achieved capabilities. Never represent synthetic test results as real-world validation.

---

# 3. COMPLETE PRODUCT MODULES

The application will consist of seven interconnected modules.

## MODULE 01 — MISSION CONTROL

Purpose: Manage rescue operations.

Features:

- Create new rescue missions.
- Assign unique mission IDs.
- Store disaster location and incident metadata.
- Manage mission status.
- Display active analysis tasks.
- Show potential survivor locations.
- Display structural alerts.
- Track connected rescue devices.
- Maintain mission history.
- Generate mission summaries.

Mission statuses:

- CREATED
- ACTIVE
- UNDER_ANALYSIS
- RESCUE_PLANNING
- COMPLETED
- ARCHIVED

Every mission must have a consistent identifier used throughout all engineering modules.

## MODULE 02 — LIFE DETECTION ENGINE

Purpose: Analyze multi-channel elastic/acoustic signals and estimate the location of possible buried human activity.

### Inputs

- CSV waveform recordings.
- WAV recordings where appropriate.
- Multi-channel sensor data.
- Sensor coordinates.
- Sampling frequency.
- Estimated propagation parameters.
- Environmental noise recordings.
- Optional live sensor input.

### Processing Pipeline

1. Signal ingestion.
2. Data validation.
3. Signal normalization.
4. Bandpass filtering.
5. Noise reduction.
6. Signal event detection.
7. GCC-PHAT time-delay estimation.
8. TDOA localization.
9. Uncertainty estimation.
10. Decoy rejection.
11. Evaluation and reporting.

### Technical Stack

- Python
- NumPy
- SciPy
- ObsPy
- Matplotlib
- GCC-PHAT
- Optional lightweight ML classification

### Important Engineering Requirements

The system must distinguish between:

- Potential human-generated vibration.
- Generator noise.
- Floodwater noise.
- General environmental vibration.
- Unknown or ambiguous signals.

A signal detection result must not automatically be interpreted as proof of a living person.

Return:

- Detection status.
- Estimated X, Y and Z coordinates.
- Signal classification.
- Confidence or detection score.
- Localization uncertainty.
- Localization error when ground truth exists.
- Decoy rejection result.
- Processing metadata.

Use realistic synthetic multi-channel data for initial testing.

Do not claim that ESC-50 or UrbanSound8K independently provides validated human-under-concrete detection training data.

## MODULE 03 — STRUCTURAL INTELLIGENCE ENGINE

Purpose: Analyze collapsed structures and determine which blocks are structurally critical.

### Inputs

- 3D rubble geometry.
- Concrete block dimensions.
- Material properties.
- Boundary conditions.
- Support conditions.
- Applied loads.
- Defect information.
- Shoring configurations.

### Processing Pipeline

1. Load 3D rubble scene.
2. Validate geometry.
3. Identify blocks and contacts.
4. Import or classify concrete defects.
5. Estimate degraded material properties.
6. Construct structural model.
7. Simulate baseline condition.
8. Simulate block removal.
9. Measure displacement.
10. Identify critical blocks.
11. Evaluate shoring configurations.
12. Calculate structural safety metrics.

### Technical Stack

- Python
- OpenSeesPy
- PyBullet
- Trimesh
- Open3D
- NumPy

### Keystone Definition

The hackathon defines a keystone as a block whose removal causes displacement greater than 5 cm.

Displacement threshold:

D > 0.05 metres

Classification:

- RED: Critical keystone or unsafe condition.
- AMBER: Uncertain or incomplete structural assessment.
- GREEN: Candidate block meeting defined simulation checks.

GREEN must never mean automatically safe for real-world removal.

### Factor of Safety

The required evaluation target is:

FoS >= 2.0

under the specified 200 kg rescuer load after recommended shoring.

The structural model must clearly document:

- Material properties.
- Boundary conditions.
- Load assumptions.
- Support configuration.
- Failure criteria.
- Structural calculation method.
- Simulation limitations.

Do not calculate FoS using arbitrary displacement values or invented capacities.

PyBullet is used for rigid-body simulation and visualization, not as a substitute for structural finite-element analysis.

OpenSeesPy is the primary structural analysis tool.

## MODULE 04 — 3D RUBBLE VISUALIZATION

Purpose: Provide a visual understanding of the collapsed structure.

Features:

- 3D rubble scene.
- Individual concrete blocks.
- Block identification.
- Victim location markers.
- Buried-life probability or uncertainty clouds.
- Crack and defect visualization.
- RED / AMBER / GREEN overlays.
- Entry holes.
- Shoring positions.
- Structural displacement visualization.
- Camera controls.
- Zoom, rotate and inspect.

Technology:

- React
- Three.js
- React Three Fiber if appropriate
- Trimesh
- Open3D

The 3D viewer must remain responsive and usable.

Use simplified geometry for the MVP instead of rendering excessively detailed models.

## MODULE 05 — RESCUE PLANNING ENGINE

Purpose: Plan candidate rescue access and extraction routes.

Features:

- Identify candidate entry holes.
- Identify victim coordinates.
- Extract traversable geometry.
- Identify blocked regions.
- Calculate candidate paths.
- Consider clearance constraints.
- Consider structural risk zones.
- Display shoring requirements.
- Visualize entry-to-victim routes.

Possible algorithms:

- A*
- RRT*
- 3D voxel/grid-based pathfinding.

The shortest path is not necessarily the safest path.

Routes must not pass through known restricted structural regions.

Any route based on incomplete geometry must be marked uncertain.

## MODULE 06 — OFFLINE DISTRIBUTED NETWORK

Purpose: Enable multiple rescue devices to access and exchange mission information without internet connectivity.

### Architecture

PC 1 is the central application server.

PC 2 provides Life Detection services.

PC 3 provides Structural Intelligence services.

Mobile devices and tablets connect to PC 1 over the same local network.

### Proposed Communication

- REST APIs for computation requests.
- WebSockets for live mission updates.
- SQLite for local persistent data.
- Local file storage for sensor recordings and 3D models.
- Local network communication over Wi-Fi LAN.

### Requirements

- No mandatory internet connectivity.
- No cloud authentication dependency.
- No external API dependency.
- Local application availability.
- Local mission persistence.
- Connection status visibility.
- Error handling when another computer disconnects.
- Synchronization of mission updates.

The first implementation should use a local Wi-Fi router without internet.

A direct device-to-device or mesh networking implementation is a later enhancement, not a mandatory assumption.

### Mobile Compatibility

Use a responsive Progressive Web App.

Android users should be able to:

- Open the local dashboard.
- Install the PWA where supported.
- View mission details.
- View victim coordinates.
- Receive structural alerts.
- View rescue routes.
- Update assigned task status.
- Communicate with the central server.

Heavy simulations remain on the PCs.

Offline caching must not be confused with live server availability. If the server is disconnected, cached screens may remain accessible, but live computation and synchronization will be unavailable.

## MODULE 07 — AI INTELLIGENCE ASSISTANT

Purpose: Provide contextual information and explain existing system results.

This is an advisory layer, not the source of engineering calculations.

### LLM

Use an optional local language model through:

- Ollama
- llama.cpp

Select a small quantized model after benchmarking available hardware.

### RAG

Use local document retrieval for:

- Rescue SOPs.
- Engineering manuals.
- Disaster response documents.
- Project documentation.
- Simulation methodology.
- Mission information.

Possible technologies:

- FAISS.
- Local embedding models.
- Python document processing.
- Local LLM.

### Example Questions

- Why is block B12 classified as RED?
- Explain the detected waveform.
- Summarize the mission.
- What are the incomplete structural assessments?
- Explain the current shoring simulation.
- Generate a mission report.

### AI Safety Requirements

The LLM must never independently:

- Declare that a person is alive.
- Declare a structural block safe.
- Approve structural removal.
- Certify structural stability.
- Invent FoS values.
- Modify simulation outputs.

It must retrieve and explain actual computational results.

If no verified result exists, it must explicitly communicate that information is unavailable.

---

# 4. THREE-PC DEVELOPMENT ALLOCATION

The development team consists of three members and three Windows 11 computers.

## PC 1 — 16 GB RAM

ROLE: CENTRAL SERVER AND RESCUE OS

Developer 1 responsibilities:

- Frontend development.
- Backend development.
- Database design.
- Mission management.
- API integration.
- Three.js visualization.
- Mobile PWA.
- Local networking.
- WebSocket synchronization.
- RAG integration.
- Final testing.

Technologies:

React, TypeScript, Tailwind CSS, Three.js, Python, FastAPI, SQLite.

PC 1 owns the central repository and final integration.

## PC 2 — 8 GB RAM

ROLE: LIFE DETECTION ENGINE

Developer 2 responsibilities:

- Sensor data processing.
- Signal filtering.
- Denoising.
- GCC-PHAT.
- TDOA.
- Signal classification.
- Decoy rejection.
- 3D localization.
- Evaluation report.

Technologies:

Python, NumPy, SciPy, ObsPy, Matplotlib.

Avoid large models and unnecessary memory-intensive processes.

## PC 3 — 8 GB RAM

ROLE: STRUCTURAL INTELLIGENCE ENGINE

Developer 3 responsibilities:

- 3D scene loading.
- Geometry processing.
- Concrete defect classification.
- Structural modeling.
- Keystone identification.
- Displacement analysis.
- Shoring simulation.
- FoS calculation.
- Evaluation report.

Technologies:

Python, OpenSeesPy, PyBullet, Trimesh, Open3D.

Use small test scenes and controlled simulations.

---

# 5. CENTRAL ARCHITECTURE AND API CONTRACTS

The three computers must communicate through standardized data structures.

Do not allow individual developers to invent incompatible output formats.

### Life Detection

POST /