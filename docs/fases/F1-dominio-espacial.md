# Fase 1 – Dominio y consulta espacial

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-1--dominio-y-consulta-espacial)
**Objetivo:** modelo `Equipamiento` en PostGIS y consulta por radio ordenada por distancia.
**Requisito:** Docker con el stack de Fase 0 funcionando (Postgres con PostGIS).

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F1-dominio-espacial.md y docs/decisiones/0002-postgis-geography.md.
Trabaja en TDD, un ciclo rojo-verde por tarea.

1. Tests unitarios de la lógica de proximidad (app/services/proximity.py):
   filtrar por radio y ordenar por distancia. Primero el test, luego la implementación.
2. Modelo Equipamiento (categoria, nombre, geom geography(Point,4326), fuente, licencia,
   descargado_en) con SQLAlchemy 2 + GeoAlchemy2, y migración Alembic.
3. Repositorio buscar_en_radio(lat, lon, radio, categoria) con ST_DWithin sobre geography.
   Test de integración contra PostGIS real (testcontainers o el compose), con casos:
   punto exactamente en el límite, sin resultados, varias categorías.

Reglas:
- Índice GIST sobre geom.
- Distancias en metros, en línea recta.
- Actualiza docs/SEGUIMIENTO.md y crea docs/DATOS.md (modelo y consulta).
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] Tests unitarios e integración en verde contra PostGIS real.
- [ ] Migración Alembic aplicable y reversible.
- [ ] Índice GIST presente (comprobado con `\d equipamientos`).
- [ ] `docs/DATOS.md` creado.
- [ ] `docs/SEGUIMIENTO.md` actualizado.
