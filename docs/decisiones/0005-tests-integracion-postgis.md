# ADR 0005: Tests de integración contra PostGIS real, sin auto-skip

**Estado:** aceptada

## Contexto
La consulta por radio depende de comportamiento de PostGIS (`ST_DWithin` sobre `geography`, índice GIST). Un mock no lo verifica. La guía de la Fase 1 pide pruebas contra PostGIS real, y CI debe seguir en verde.

## Decisión
- Las pruebas de integración usan el PostGIS real: el del compose en local y un servicio `postgis:16-3.4` en GitHub Actions. Se usa la misma imagen en ambos sitios.
- Testcontainers queda descartado por ahora: añadiría una dependencia y requeriría Docker dentro del runner de tests. Se puede revisar si el compose deja de bastar.
- Sin auto-skip: si no hay base de datos, los tests de integración fallan. Un skip silencioso daría verde sin haber probado nada.
- Marcador `integration` registrado en `pyproject.toml`.
- Cada test corre en una transacción que se revierte; el esquema se crea con `alembic upgrade head` una vez por sesión.

## Consecuencias
- Hace falta `docker compose up -d postgis` para ejecutar `pytest` completo en local.
- CI lleva un servicio de base de datos; el primer push a `main` o un PR validará el servicio.
- `ST_DWithin` no es exacto en el límite del radio (~1 µm). Los tests usan margen de milímetros. Detalle en [DATOS.md](../DATOS.md).
