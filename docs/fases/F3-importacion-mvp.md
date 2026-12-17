# Fase 3 – Importación de colegios y endpoint MVP

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-3--importación-de-colegios-y-endpoint-mvp)
**Objetivo:** cargar los equipamientos educativos municipales y servir `GET /entorno?direccion=`.
**Bloqueante:** confirmar el catálogo exacto y la licencia de la capa en datos.madrid.es antes de empezar.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F3-importacion-mvp.md y docs/DATOS.md.
Trabaja en TDD. Los datos de prueba son una muestra real guardada en tests/fixtures/capas/.

1. Normalizador (app/services/normalizer.py) con tests sobre la muestra: reproyección
   ETRS89 -> WGS84, campos nulos, duplicados. Implementación después.
2. Job arq idempotente (app/workers/importar.py): upsert por id externo y registro de
   descargado_en. Test: reimportar no duplica filas y actualiza las modificadas.
3. Endpoint GET /entorno?direccion=...: geocodifica, consulta radios 500 m y 1 km,
   devuelve JSON agrupado por categoría con fuente, licencia y fecha, y el aviso
   "proximidad, no ranking de admisión". Test de contrato del esquema y un e2e
   con el stack levantado.

Reglas:
- Todo elemento devuelto lleva fuente, licencia y fecha (test que lo verifica).
- La respuesta indica que la distancia es en línea recta.
- Crea docs/CAPAS.md (catálogo con fuente y licencia) y actualiza el OpenAPI con ejemplos.
- Un ADR si decides usar n8n o EventBridge para disparar la importación.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] Normalizador probado con muestra real.
- [ ] Reimportación idempotente verificada.
- [ ] `GET /entorno` con contrato y e2e en verde.
- [ ] `docs/CAPAS.md` y OpenAPI con ejemplos.
- [ ] `docs/SEGUIMIENTO.md` actualizado.
