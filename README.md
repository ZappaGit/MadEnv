# MadEnv

An API that, given an address or a development in Madrid, returns the nearby facilities and services (schools, health centres, green areas, transport, points of interest). Each result includes its distance, its source, and the date it was downloaded.

## Status

Phase 1 (domain model and spatial query) is done. Phase 2 (geocoding) is next. See [docs/SEGUIMIENTO.md](docs/SEGUIMIENTO.md) for the full roadmap and progress.

## Quick start

Requirements: Python 3.12 and Docker (for PostGIS).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

docker compose up -d postgis     # PostGIS 16 + 3.4 on localhost:5432
alembic upgrade head             # create the schema
pytest                           # unit + integration tests (integration needs PostGIS)
uvicorn app.main:app --reload
```

The database URL is read from `DATABASE_URL` (default: `postgresql+psycopg://entorno:entorno@localhost:5432/entorno`). The default credentials are for local development only.

To run the full stack in containers: `docker compose up -d` starts the API, PostGIS and Redis. The import worker lives in the `worker` profile until Phase 3 (see [ADR 0004](docs/decisiones/0004-worker-compose-en-perfil.md)).

## Documentation

- [CONTRIBUTING.md](CONTRIBUTING.md): TDD workflow and commands.
- [docs/DATOS.md](docs/DATOS.md): data model and the spatial query.
- [docs/decisiones/](docs/decisiones/): architecture decision records (ADRs).

Project documentation is written in Spanish.

## Scope (MVP)

- Input: an address in the city of Madrid.
- One layer: municipal educational facilities.
- Fixed search radii (500 m and 1 km).
- Endpoint `GET /entorno?direccion=...` (planned for Phase 3).

## Principles

- This is proximity, not a ranking. Public-school admission criteria are public and regulated, and the response says so.
- Every returned item carries its source, licence and download date.
- Geocoding results are cached persistently to avoid repeated calls to CartoCiudad.
- Distances are straight-line metres (PostGIS `geography`), not walking distances.

## Open questions

- Exact catalogue of municipal layers and their reuse licence.
- Whether public transport (EMT, Metro, BiciMAD) is in the MVP or a later phase.
- Whether the service is published for other labs or kept for internal use only.
