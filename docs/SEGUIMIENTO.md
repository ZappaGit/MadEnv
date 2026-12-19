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
| 1.1 | Tests y lógica de proximidad | ✅ | 2026-12-18 |
| 1.2 | Modelo Equipamiento y migración Alembic | ✅ | 2026-12-18 |
| 1.3 | Repositorio `buscar_en_radio` con PostGIS real | ✅ | 2026-12-18 |

**Tokens (real / estimado):** — / 0,4 M entrada, 50 k salida
**Coste AWS:** 0

## Fase 2 – Geocodificación

Prompt de la fase: [docs/fases/F2-geocodificacion.md](fases/F2-geocodificacion.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 2.1 | Cliente CartoCiudad con fixtures (respuestas reales capturadas; sin red en tests) | ✅ | 2026-12-19 |
| 2.2 | Caché persistente (`geocode_cache`, migración 0002) y Redis delante ([ADR 0006](decisiones/0006-cache-geocodificacion.md)) | ✅ | 2026-12-19 |
| 2.3 | Mapa de errores 422/502 en `GET /geocodificar` ([GEOCODIFICACION.md](GEOCODIFICACION.md)) | ✅ | 2026-12-19 |

**Tokens (real / estimado):** — / 0,4 M entrada, 50 k salida
**Coste AWS:** 0

## Fase 3 – Importación de colegios y endpoint MVP

Prompt de la fase: [docs/fases/F3-importacion-mvp.md](fases/F3-importacion-mvp.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 3.0 | Confirmar catálogo y licencia en datos.madrid.es: dataset [300614-0](https://datos.madrid.es/dataset/300614-0-centros-educativos), licencia CC BY 4.0 leída en la página del dataset ([CAPAS](CAPAS.md)) | ✅ | 2026-12-19 |
| 3.1 | Normalizador con muestra real (`tests/fixtures/capas/`). **Cambio respecto al prompt:** no hay reproyección ETRS89→WGS84 porque la fuente ya publica WGS84; se valida que las coordenadas sean finitas y estén en la caja de la Comunidad de Madrid | ✅ | 2026-12-19 |
| 3.2 | Job de importación idempotente (arq, `INSERT … ON CONFLICT`); migración 0003 | ✅ | 2026-12-19 |
| 3.3 | `GET /entorno` con contrato, e2e por HTTP y OpenAPI con ejemplos | ✅ | 2026-12-19 |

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
- Catálogo y licencia de la capa de colegios: resueltos (CC BY 4.0, dataset 300614-0; ver [CAPAS](CAPAS.md)). Abiertos para las capas de la Fase 4.
- Alcance de «colegios»: la capa incluye colegios públicos y concertados/privados (`ColegiosPublicos` + `ColegiosPrivadosConcertados`), no solo municipales. Pendiente de confirmar con el usuario.
- Worker de Compose: resuelto en la Fase 3. `app.workers.importar` y `arq` existen, así que el worker ya no va en perfil ([ADR 0004](decisiones/0004-worker-compose-en-perfil.md), superada).
- CI en remoto sin validar: pendiente de un push o PR autorizado. Desde la Fase 3 necesita dos servicios, `postgis` (Fase 1) y `redis` (el test e2e de `/entorno` usa Redis real en `/15`).
- Empaquetado (regresión de Fase 1, corregida en Fase 2): `pip install -e` fallaba por la detección de paquetes en layout plano (`app` y `migrations` a la vez). Se fija `[tool.setuptools.packages.find] include = ["app*"]`. Verificado con instalación editable y `docker compose build api`; el CI remoto sigue sin validar.
- Tests de integración: comparten la base de datos local, así que cada test borra solo sus claves dentro de su transacción. No ejecutar la API contra la base de tests sin limpiar después.
