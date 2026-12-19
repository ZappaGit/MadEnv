# MadEnv

An API that, given an address or a development in Madrid, returns the nearby facilities and services (schools, health centres, green areas, transport, points of interest). Each result includes its distance, its source, and the date it was downloaded.

## Status

Phases 1 (domain model and spatial query), 2 (geocoding with CartoCiudad, Redis and Postgres cache) and 3 (school import and `GET /entorno`) are done. Phase 4 (more layers) is next. See [docs/SEGUIMIENTO.md](docs/SEGUIMIENTO.md) for the full roadmap and progress.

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

To run the full stack in containers: `docker compose up -d` starts the API, the import worker, PostGIS and Redis.

To load the school layer (CC BY 4.0, see [docs/CAPAS.md](docs/CAPAS.md)): `python -m app.workers.encolar` enqueues the import in the worker. The import is idempotent: running it again updates rows instead of duplicating them.

## Documentation

- [CONTRIBUTING.md](CONTRIBUTING.md): TDD workflow and commands.
- [docs/DATOS.md](docs/DATOS.md): data model and the spatial query.
- [docs/GEOCODIFICACION.md](docs/GEOCODIFICACION.md): geocoding flow, classification rules and error map.
- [docs/CAPAS.md](docs/CAPAS.md): data sources, licences and categories included or excluded.
- [docs/decisiones/](docs/decisiones/): architecture decision records (ADRs).

Project documentation is written in Spanish.

## Scope (MVP)

- Input: an address in the city of Madrid.
- One layer: schools (public, state-subsidised and private), see [docs/CAPAS.md](docs/CAPAS.md). This differs from the earlier «municipal» wording; scope to be confirmed.
- Fixed search radii (500 m and 1 km).
- Endpoint `GET /entorno?direccion=...`: equipamientos within 500 m and 1 km, grouped by category, each with its source, licence and download date.

## Principles

- This is proximity, not a ranking. Public-school admission criteria are public and regulated, and the response says so.
- Every returned item carries its source, licence and download date.
- Geocoding results are cached persistently to avoid repeated calls to CartoCiudad.
- Distances are straight-line metres (PostGIS `geography`), not walking distances.

## Open questions

- Exact catalogue of municipal layers and their reuse licence.
- Whether public transport (EMT, Metro, BiciMAD) is in the MVP or a later phase.
- Whether the service is published for other labs or kept for internal use only.
