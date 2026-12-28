# Seguimiento del proyecto

Se actualiza al cerrar cada tarea y cada fase. Una fase no se da por cerrada sin esta actualización.

Leyenda: ⬜ pendiente · 🔄 en curso · ✅ hecho

## Fase 0 – Andamiaje y seguimiento

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 0.1 | Estructura Python (`pyproject.toml`, `app/`, `tests/`) | ✅ | 2026-12-17 |
| 0.2 | Test rojo y verde de `GET /health` | ✅ | 2026-12-17 |
| 0.3 | ruff y mypy configurados y en verde | ✅ | 2026-12-17 |
| 0.4 | `docker compose up -d` levanta api, postgis y redis; `curl localhost:8000/health` → `{"status":"ok"}` (HTTP 200). `Dockerfile` construye la imagen. El worker va en perfil `worker` porque `app.workers.importar` no existe aún ([ADR 0004](decisiones/0004-worker-compose-en-perfil.md)). Antes de la corrección, `up -d` fallaba al arrancar el worker | ✅ | 2026-12-17 |
| 0.5 | CI validado en local con Python 3.12 (`.venv` con uv): YAML correcto, `pip install -e ".[dev]"`, `ruff check .`, `mypy`, `pytest -q` en verde. Ejecutado en remoto en el PR #1 (GitHub Actions, run 50078570009): success | ✅ | 2026-12-17 |
| 0.6 | ADR iniciales (Redis, PostGIS geography, AWS) | ✅ | 2026-12-17 |
| 0.7 | `README.md` y `CONTRIBUTING.md` | ✅ | 2026-12-17 |

**Tokens (real / estimado):** real (telemetría Claude Code, repo `madenv`, últimos 30 días, 2 sesiones): entrada 0,19 M, salida 0,04 M, cache lectura 4,13 M, cache creación 0,16 M / estimado: 0,2 M entrada, 20 k salida
**Coste IA (real estimado, no facturación):** 1,05 USD (Opus 5.5 0,90 USD; Haiku 5.5 0,15 USD)
**Coste AWS (real / estimado):** 0 / 0 (sin despliegue)

Prompt de la fase: [docs/fases/F0-andamiaje.md](fases/F0-andamiaje.md)

## Fase 1 – Dominio y consulta espacial

Prompt de la fase: [docs/fases/F1-dominio-espacial.md](fases/F1-dominio-espacial.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 1.1 | Tests y lógica de proximidad (`app/services/proximity.py`) | ✅ | 2026-12-28 |
| 1.2 | Modelo Equipamiento y migración Alembic, aplicable y reversible. Índice GIST comprobado con `\d equipamientos` | ✅ | 2026-12-28 |
| 1.3 | Repositorio `buscar_en_radio` con PostGIS real. Con 50.000 puntos sintéticos, `EXPLAIN` confirma que usa el índice GIST | ✅ | 2026-12-28 |
| 1.4 | PostGIS como servicio en CI y [DATOS.md](DATOS.md) | ✅ | 2026-12-28 |

**Tokens (real / estimado):** sin medir / 0,4 M entrada, 50 k salida
**Coste AWS:** 0

## Fase 2 – Geocodificación

Prompt de la fase: [docs/fases/F2-geocodificacion.md](fases/F2-geocodificacion.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 2.1 | Cliente CartoCiudad con fixtures reales y coincidencia exacta ([ADR 0006](decisiones/0006-coincidencia-exacta-geocodificacion.md)) | ✅ | 2026-12-28 |
| 2.2 | Caché persistente y Redis. Segunda llamada verificada sin petición HTTP | ✅ | 2026-12-28 |
| 2.3 | Mapa de errores 422/502 en `GET /geocodificar` ([GEOCODIFICACION.md](GEOCODIFICACION.md)) | ✅ | 2026-12-28 |

**Tokens (real / estimado):** sin medir / 0,4 M entrada, 50 k salida
**Coste AWS:** 0

## Fase 3 – Importación de colegios y endpoint MVP

Prompt de la fase: [docs/fases/F3-importacion-mvp.md](fases/F3-importacion-mvp.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 3.0 | Confirmar catálogo y licencia en datos.madrid.es (bloqueante) | ⬜ | |
| 3.1 | Normalizador con muestra real | ⬜ | |
| 3.2 | Job de importación idempotente | ⬜ | |
| 3.3 | `GET /entorno` con contrato y e2e | ⬜ | |

**Tokens (real / estimado):** — / 0,7 M entrada, 80 k salida
**Coste AWS:** 0

## Fase 4 – Más capas

Prompt de la fase: [docs/fases/F4-mas-capas.md](fases/F4-mas-capas.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 4.1 | Centros de salud | ⬜ | |
| 4.2 | Zonas verdes | ⬜ | |
| 4.3 | POIs | ⬜ | |
| 4.4 | Transporte (solo tras confirmar licencia) | ⬜ | |

**Tokens (real / estimado):** — / 0,8 M entrada, 100 k salida
**Coste AWS:** 0

## Fase 4b – Acceso para agentes (B2A)

Prompt de la fase: [docs/fases/F4b-agentes-mcp.md](fases/F4b-agentes-mcp.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 4b.1 | OpenAPI apto para agentes y `/llms.txt` | ⬜ | |
| 4b.2 | Servidor MCP con herramientas | ⬜ | |
| 4b.3 | API keys y rate limit | ⬜ | |

**Tokens (real / estimado):** — / 0,3 M entrada, 40 k salida
**Coste AWS:** +0–10 USD/mes

## Fase 4c – Contexto residencial (Catastro)

Prompt de la fase: [docs/fases/F4c-catastro-residencial.md](fases/F4c-catastro-residencial.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 4c.0 | Confirmar licencia, tamaño y calidad del dato (bloqueante, se puede adelantar) | ⬜ | |
| 4c.1 | Modelo `Edificio` y migración Alembic | ⬜ | |
| 4c.2 | Normalizador del GML con muestra real | ⬜ | |
| 4c.3 | Job de importación idempotente | ⬜ | |
| 4c.4 | Repositorio `resumen_residencial` con PostGIS real | ⬜ | |
| 4c.5 | Bloque `residencial` en `GET /entorno` | ⬜ | |
| 4c.6 | Estudio de urbanizaciones y ADR | ⬜ | |

**Tokens (real / estimado):** — / sin estimar
**Coste AWS:** sin estimar; depende del tamaño medido en 4c.0

## Fase 5 – Endurecimiento y despliegue en AWS

Prompt de la fase: [docs/fases/F5-endurecimiento-aws.md](fases/F5-endurecimiento-aws.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 5.1 | Versionado `/v1` y caché con invalidación | ⬜ | |
| 5.2 | Logs y métricas | ⬜ | |
| 5.3 | Infra AWS validada (sin aplicar) | ⬜ | |
| 5.4 | Despliegue (con confirmación previa) | ⬜ | |

**Tokens (real / estimado):** — / 1,0 M entrada, 120 k salida
**Coste AWS (real / estimado):** — / 15–80 USD/mes según opción A o B

## Decisiones abiertas
- Catálogo exacto de capas y licencia (bloquea Fase 3).
- Caché de geocodificación: guarda la dirección tal como se escribe, incluidos piso y puerta. Decidir antes de publicar el servicio.
- Licencia de Catastro y calidad de `numberOfDwellings` (bloquea la importación de la Fase 4c, [ADR 0005](decisiones/0005-catastro-en-madenv.md)).
- Qué cuenta como urbanización y cómo cubrir la búsqueda por urbanización que promete el README, sin fase asignada (la tarea 4c.6 estudia solo la definición).
- Worker de Compose: en perfil `worker` hasta que exista `app.workers.importar` y `arq` en dependencias (Fase 3, [ADR 0004](decisiones/0004-worker-compose-en-perfil.md)).
- CI en remoto (GitHub Actions) sin validar: pendiente de un push autorizado.
