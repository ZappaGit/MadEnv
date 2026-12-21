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
| 4.1 | Centros de salud: solo `CentrosSalud` (131 de 279 entradas del feed), CC BY 4.0, [ficha](capas/centros-salud.md). Parámetros `categorias` y `radio` en `GET /entorno` según [ADR 0007](decisiones/0007-parametros-categorias-y-radio.md) (propuesta) | ✅ | 2026-12-20 |
| 4.2 | Zonas verdes: parques y jardines municipales de 200761-0 (182 de 203 entradas; las 21 sin categoría se descartan), CC BY 4.0, [ficha](capas/zonas-verdes.md). No cubre el inventario completo de zonas verdes (300153-0) | ✅ | 2026-12-20 |
| 4.3 | POIs: museos (`museo`, 39) y monumentos (`monumento`, 26) de 201132-0, CC BY 4.0, [ficha](capas/pois.md). Alcance decidido aquí (el prompt no lo definía): pendiente de confirmar con el usuario | ✅ | 2026-12-20 |
| 4.4a | Estaciones de BiciMAD: 681 de 683 (descarta 1 inactiva y 1 virtual), CC BY 4.0, [ficha](capas/estaciones-bicimad.md) | ✅ | 2026-12-21 |
| 4.4b | Aparcabicis municipales: 1067 de 1067, CC BY 4.0, [ficha](capas/aparcabicis.md) | ✅ | 2026-12-21 |
| 4.4c | Biciparks de EMT: 13 de 13, licencia EMT con atribución «Powered by EMT de Madrid», [ficha](capas/biciparks-emt.md) | ✅ | 2026-12-21 |
| 4.4d | Paradas de EMT: 4 946 paradas (agrupadas por código; 185 filas caducadas descartadas), ED50 reproyectado con pyproj y validado contra la ruta oficial de la línea 001, licencia EMT con atribución, [ficha](capas/paradas-emt.md), [ADR 0008](decisiones/0008-formatos-reproyeccion-y-atribucion-emt.md) (propuesta) | ✅ | 2026-12-21 |
| 4.4e | Aparcamientos de EMT: 33 de 33 (incluidos los disuasorios; decisión de alcance a confirmar), licencia EMT, [ficha](capas/aparcamientos-emt.md) | ✅ | 2026-12-21 |
| 4.4f | Metro y Cercanías: no están en datos.madrid.es; búsqueda en el portal del CRTM pendiente | ⬜ | |

**Tokens (real / estimado):** — / 0,8 M entrada, 100 k salida
**Coste AWS:** 0

## Fase 4b – Acceso para agentes (B2A)

Prompt de la fase: [docs/fases/F4b-agentes-mcp.md](fases/F4b-agentes-mcp.md)

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 4b.1 | OpenAPI apto para agentes: `operationId` explícito, descripción de cuándo usar cada operación, errores con `sugerencia` obligatoria (incluido 404/405), `GET /capas`, `GET /llms.txt` generado desde la OpenAPI, `limite` y `compacto` en `/entorno` con `fuentes` | ✅ | 2026-12-21 |
| 4b.2 | Servidor MCP en `/mcp/` (FastMCP 4.x, Streamable HTTP) con `buscar_entorno`, `listar_capas` y `geocodificar`. Las herramientas llaman a la API REST en proceso con la clave del cliente. Tests de contrato con cliente MCP por HTTP real | ✅ | 2026-12-21 |
| 4b.3 | API keys por cliente (hash SHA-256 en `claves_api`, migración 0004, CLI `python -m app.cli crear-clave`) y límite de 60 peticiones por clave y minuto en Redis, con 429 y `Retry-After`. Fallo abierto si Redis cae ([ADR 0009](decisiones/0009-claves-api-y-limite-por-clave.md)) | ✅ | 2026-12-21 |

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
- Fase 4, alcance de cada capa (pendiente de confirmar con el usuario): centros de salud solo `CentrosSalud` (sin hospitales ni salud mental); zonas verdes solo los parques municipales principales de 200761-0 (no el inventario 300153-0); POIs = museos y monumentos (el prompt no definía qué es un POI).
- [ADR 0007](decisiones/0007-parametros-categorias-y-radio.md) (`categorias` y `radio` en `/entorno`) está en estado propuesta: implementada y probada, pendiente de revisión.
- Transporte (4.4): importadas BiciMAD, aparcabicis, biciparks EMT, paradas EMT y aparcamientos EMT. Decisiones a confirmar: que los aparcamientos de coche cuenten como transporte (4.4e), y si se incluyen los aparcamientos municipales disuasorios y para residentes. Metro y Cercanías (4.4f): la licencia del CRTM exige compartir igual y no está confirmada para esta API; pendiente de tu decisión.
- Worker de Compose: resuelto en la Fase 3. `app.workers.importar` y `arq` existen, así que el worker ya no va en perfil ([ADR 0004](decisiones/0004-worker-compose-en-perfil.md), superada).
- CI en remoto sin validar: pendiente de un push o PR autorizado. Desde la Fase 3 necesita dos servicios, `postgis` (Fase 1) y `redis` (el test e2e de `/entorno` usa Redis real en `/15`).
- Empaquetado (regresión de Fase 1, corregida en Fase 2): `pip install -e` fallaba por la detección de paquetes en layout plano (`app` y `migrations` a la vez). Se fija `[tool.setuptools.packages.find] include = ["app*"]`. Verificado con instalación editable y `docker compose build api`; el CI remoto sigue sin validar.
- Fase 4b, pendiente de tu revisión: (a) el límite de Redis falla abierto ([ADR 0009](decisiones/0009-claves-api-y-limite-por-clave.md)); (b) el MCP vive en `/mcp/` con barra final, porque `/mcp` redirige; (c) la base de desarrollo necesita `alembic upgrade head` para la tabla `claves_api` antes de crear claves; (d) F4b se apoya en cambios sin commit de F4 (capas y `/entorno`), que conviene separar en commits al revisar. Comprobado: `docker compose build api` construye con `fastmcp`; `POST /mcp/` con `Host: madenv.example.com` responde 200 (la protección de Host de FastMCP no bloquea el dominio público en esta configuración; revisar detrás del balanceador de F5). (e) `docs/` está en `.gitignore`: `docs/AGENTES.md` y el ADR 0009 no se versionan hasta decidir si se fuerzan o se des-ignora la carpeta.
- Tests de integración: comparten la base de datos local, así que cada test borra solo sus claves dentro de su transacción. No ejecutar la API contra la base de tests sin limpiar después.
