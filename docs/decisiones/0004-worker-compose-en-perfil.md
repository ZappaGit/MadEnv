# ADR 0004: Worker de Compose en perfil opcional hasta la Fase 3

**Estado:** sustituida el 2026-12-29. El módulo ya existe (Fase 3): el worker arranca sin perfil y un servicio `migrar` aplica antes las migraciones.

## Contexto
`docker-compose.yml` define el servicio `worker` con `arq app.workers.importar.WorkerSettings`. Ese módulo aún no existe (llega en la Fase 3) y `arq` no está en las dependencias, así que la imagen tampoco lo incluye.

Se probó `docker compose up -d` tal cual (2026-12-17): el worker falla con `exec: "arq": executable file not found in $PATH` y Compose detiene también el servicio `api`, que queda en estado `Created` sin arrancar.

## Decisión
Asignar al servicio `worker` el perfil `worker` (`profiles: ["worker"]`). Un `docker compose up -d` sin flags levanta `api`, `postgis` y `redis`. El worker se arranca con `docker compose --profile worker up -d` una vez exista el módulo.

## Consecuencias
- El stack por defecto arranca y `/health` responde.
- Al empezar la Fase 3 hay que quitar el perfil o documentar el flag `--profile worker` en el README, y añadir `arq` a las dependencias.
- Compose no valida que el módulo exista hasta que se arranca el perfil; el riesgo queda acotado a quien use el perfil antes de tiempo.
