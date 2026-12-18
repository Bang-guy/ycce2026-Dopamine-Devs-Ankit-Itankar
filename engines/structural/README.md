# PC 3 Structural Intelligence Engine

## Run locally

```powershell
py -m pip install -r engines/structural/requirements.txt
py -m uvicorn engines.structural.api:app --host 0.0.0.0 --port 8002
```

Open `http://localhost:8002/docs` for the offline API documentation.

## Provided endpoints

- `GET /health`
- `POST /api/structure/analyze`
- `POST /api/structure/shoring`

## Safety and modeling limitations

The initial implementation validates scenes and applies the project keystone threshold:

```text
displacement > 0.050 metres
```

It does not claim that a structural result is real-world safe. Displacements and shoring
Factor of Safety values must be supplied by an engineering simulation or calculation.
