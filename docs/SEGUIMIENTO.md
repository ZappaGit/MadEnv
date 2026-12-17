# Seguimiento del proyecto

Se actualiza al cerrar cada tarea y cada fase. Una fase no se da por cerrada sin esta actualización.

Leyenda: ⬜ pendiente · 🔄 en curso · ✅ hecho

## Fase 0 – Andamiaje y seguimiento

| # | Tarea | Estado | Fecha |
|---|---|---|---|
| 0.1 | Estructura Python (`pyproject.toml`, `app/`, `tests/`) | ✅ | 2026-12-17 |
| 0.2 | Test rojo y verde de `GET /health` | ✅ | 2026-12-17 |
| 0.3 | ruff y mypy configurados y en verde | ✅ | 2026-12-17 |
| 0.4 | `docker-compose.yml` y `Dockerfile` escritos (sin probar: Docker no instalado) | 🔄 | 2026-12-17 |
| 0.5 | CI en GitHub Actions (ruff, mypy, pytest) escrito (sin ejecutar en remoto) | 🔄 | 2026-12-17 |
| 0.6 | ADR iniciales (Redis, PostGIS geography, AWS) | ✅ | 2026-12-17 |
| 0.7 | `README.md` y `CONTRIBUTING.md` | ✅ | 2026-12-17 |

**Tokens (real / estimado):** pendiente de medir / 0,2 M entrada, 20 k salida
**Coste AWS (real / estimado):** 0 / 0 (sin despliegue)

## Decisiones abiertas
- Catálogo exacto de capas y licencia (bloquea Fase 3).
- Docker no está instalado en el equipo: Compose no puede probarse localmente hasta instalarlo.
