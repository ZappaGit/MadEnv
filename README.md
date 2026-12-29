# MadEnv

API que, dada una dirección o una urbanización de Madrid, devuelve los equipamientos y servicios de alrededor (colegios, centros de salud, zonas verdes, transporte, puntos de interés) con distancia, fuente y fecha de actualización.

## Estado

Fase 3 (MVP: colegios y `GET /entorno`). Ver [docs/SEGUIMIENTO.md](docs/SEGUIMIENTO.md).

## Arranque local

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -e ".[dev]"
docker compose up -d postgis redis
alembic upgrade head
python -m app.workers.importar
pytest
uvicorn app.main:app --reload
```

Con Docker basta `docker compose up -d`: aplica las migraciones, levanta la API, PostGIS y Redis, y el worker importa los datos.

```bash
curl -G localhost:8000/entorno --data-urlencode "direccion=Calle de Alcalá 50"
```

Devuelve los centros a 1 km o menos, con distancia, tipo, fuente, licencia y fecha, y los totales a 500 m y 1 km. Documentación interactiva en `/docs`.

## Documentación

- [CONTRIBUTING.md](CONTRIBUTING.md): flujo TDD y comandos.
- [docs/DATOS.md](docs/DATOS.md): modelo de datos, consulta por radio y migraciones.
- [docs/GEOCODIFICACION.md](docs/GEOCODIFICACION.md): direcciones, mapa de errores y caché.
- [docs/CAPAS.md](docs/CAPAS.md): datos importados, licencias y limitaciones.
- [docs/decisiones/](docs/decisiones/): decisiones de arquitectura (ADR).

## Alcance inicial (MVP)

- Entrada: dirección de Madrid capital.
- Una capa: centros educativos (públicos, concertados y privados).
- Radio fijo (500 m y 1 km).
- Endpoint `GET /entorno?direccion=...`.

## Principios

- Es proximidad, no un ranking: los criterios de admisión escolar son públicos y regulados, y la respuesta lo indica.
- Cada elemento devuelto lleva fuente, licencia y fecha de descarga.
- Caché de geocodificación persistente para no repetir llamadas a CartoCiudad.

## Pendiente de decidir

- Si se incluye transporte (EMT, Metro, BiciMAD) desde el MVP o en una fase posterior.
- Si el servicio se publica para otros laboratorios o solo para uso propio.
