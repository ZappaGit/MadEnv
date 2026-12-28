# MadEnv

API que, dada una dirección o una urbanización de Madrid, devuelve los equipamientos y servicios de alrededor (colegios, centros de salud, zonas verdes, transporte, puntos de interés) con distancia, fuente y fecha de actualización.

## Estado

Fase 2 (geocodificación). Ver [docs/SEGUIMIENTO.md](docs/SEGUIMIENTO.md).

## Arranque local

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -e ".[dev]"
docker compose up -d postgis redis
alembic upgrade head
pytest
uvicorn app.main:app --reload
```

Stack con Docker: `docker compose up -d` (levanta API, PostGIS y Redis). El worker de importación está en el perfil `worker` hasta la Fase 3 (ver [ADR 0004](docs/decisiones/0004-worker-compose-en-perfil.md)).

## Documentación

- [CONTRIBUTING.md](CONTRIBUTING.md): flujo TDD y comandos.
- [docs/DATOS.md](docs/DATOS.md): modelo de datos, consulta por radio y migraciones.
- [docs/GEOCODIFICACION.md](docs/GEOCODIFICACION.md): direcciones, mapa de errores y caché.
- [docs/decisiones/](docs/decisiones/): decisiones de arquitectura (ADR).

## Alcance inicial (MVP)

- Entrada: dirección de Madrid capital.
- Una capa: equipamientos educativos municipales.
- Radio fijo (500 m y 1 km).
- Endpoint `GET /entorno?direccion=...`.

## Principios

- Es proximidad, no un ranking: los criterios de admisión escolar son públicos y regulados, y la respuesta lo indica.
- Cada elemento devuelto lleva fuente, licencia y fecha de descarga.
- Caché de geocodificación persistente para no repetir llamadas a CartoCiudad.

## Pendiente de decidir

- Catálogo exacto de capas del Ayuntamiento y su licencia de reutilización.
- Si se incluye transporte (EMT, Metro, BiciMAD) desde el MVP o en una fase posterior.
- Si el servicio se publica para otros laboratorios o solo para uso propio.
