# PC 3 Structural Intelligence Engine

## Run locally

Run these commands from the repository root in PowerShell. The PC 3 solver
environment uses Python 3.11 for Windows OpenSeesPy compatibility. Create the
virtual environment once; the environment directory is ignored by Git.

```powershell
py -3.11 -m venv .venv-pc3
.\.venv-pc3\Scripts\python.exe -m pip install -r .\engines\structural\requirements.txt
.\.venv-pc3\Scripts\python.exe -m uvicorn engines.structural.api:app --host 0.0.0.0 --port 8002
```

Open `http://localhost:8002/docs` for the offline API documentation.

Run the structural API tests with:

```powershell
.\.venv-pc3\Scripts\python.exe -m pytest .\tests -q
```

## Provided endpoints

- `GET /health`
- `GET /api/structure/scenarios/{scene_id}`
- `POST /api/structure/analyze`
- `POST /api/structure/analyze-removals`
- `POST /api/structure/shoring`

The bundled `synthetic_rubble_01` scenario can be loaded from
`data/rubble/scenarios/synthetic_rubble_01.json`. It is synthetic test data,
not a validated model of a real structure.

`engines.structural.geometry.scene_to_mesh` converts the validated scene into
a Trimesh scene with one metre-based box mesh per block. This is geometry for
inspection and visualization only; it does not calculate structural stability.

## Safety and modeling limitations

The initial implementation validates scenes and applies the project keystone threshold:

```text
displacement > 0.050 metres
```

It does not claim that a structural result is real-world safe. Displacements and shoring
Factor of Safety values must be supplied by an engineering simulation or calculation.

## Solver verification benchmark

`engines.structural.simulation.simulate_cantilever_tip_displacement` runs a linear
elastic, two-dimensional OpenSeesPy cantilever benchmark. It uses SI units and a
downward point load; its result is tested against the Euler-Bernoulli cantilever
tip-deflection equation. This benchmark verifies the solver installation and units.
It is not a rubble model and must not be used to infer rescue safety or Factor of Safety.

`simulate_midspan_support_removal` compares the displacement of a simply supported
elastic beam before and after its midspan support is removed. The test uses a 200 kg
equivalent vertical load and checks the unsupported beam against the analytical
simply-supported beam solution. This is a controlled support-removal surrogate only;
it does not represent a concrete block, rubble contact, or rescue recommendation.

`POST /api/structure/analyze-removals` evaluates removing each scene block once using
a 1D vertical spring-network surrogate. The request must explicitly provide
`density_kg_m3`, `contact_stiffness_n_m`, and `gravity_m_s2`; `applied_loads_n` can
specify additional downward loads by block ID. Each result compares the remaining
blocks' displacements to the baseline. Cases without a ground load path are reported
as `NO_LOAD_PATH`, without inventing a displacement. This model excludes 3D contact,
one-way contact, friction, rotation, cracking, and material failure. Support links act
as bilateral linear springs, including tension, which is not realistic for many rubble contacts.
