# Fase 0 – Andamiaje y seguimiento

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-0--andamiaje-y-seguimiento)
**Objetivo:** proyecto Python ejecutable, tests y lint en verde, stack Docker definido, CI y documentación base.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md y docs/fases/F0-andamiaje.md. Trabaja en TDD.

Pendiente de la Fase 0:
- 0.4 Verificar docker-compose.yml y Dockerfile. Si Docker está instalado,
  levanta el stack con `docker compose up -d` y comprueba que
  `curl localhost:8000/health` devuelve {"status":"ok"}. Si no, dilo y no lo marques como hecho.
- 0.5 Validar el workflow de CI (sintaxis y comandos) y ejecutar localmente los mismos pasos:
  ruff check, mypy, pytest.

Reglas:
- No marques ninguna tarea como ✅ sin evidencia (salida de comando).
- Actualiza docs/SEGUIMIENTO.md con estado, fecha y tokens reales.
- Un ADR nuevo en docs/decisiones/ si tomas una decisión no recogida.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [x] `pytest`, `ruff check .` y `mypy` en verde (2026-12-17; `pytest` requería `pythonpath = ["."]` en `pyproject.toml`).
- [x] Stack Compose levantado y `/health` responde (2026-12-17: `docker compose up -d` → api, postgis y redis en marcha; `curl localhost:8000/health` → `{"status":"ok"}`, HTTP 200). El worker va en perfil `worker` ([ADR 0004](../decisiones/0004-worker-compose-en-perfil.md)).
- [ ] CI validado (en local sí, con Python 3.12: ruff, mypy y pytest en verde; en remoto, pendiente: no se ha hecho push).
- [x] `docs/SEGUIMIENTO.md` actualizado con tokens y coste reales (telemetría Claude Code, 2026-12-17; coste estimado 1,05 USD).
