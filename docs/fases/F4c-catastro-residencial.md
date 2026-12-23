# Fase 4c – Contexto residencial (Catastro)

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-4c--contexto-residencial-catastro)
**Objetivo:** devolver el número de viviendas y edificios residenciales alrededor de una dirección, y decidir con datos si se pueden estimar urbanizaciones.
**Requisito:** MVP estable (Fase 3). Las comprobaciones previas (paso 0) se pueden adelantar.
**Bloqueante:** confirmar la licencia de Catastro y la calidad de `numberOfDwellings` antes de importar.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F4c-catastro-residencial.md, docs/DATOS.md y
docs/decisiones/0005-catastro-en-madenv.md.
Trabaja en TDD. Ningún test llama a la red real: usa una muestra real recortada en
tests/fixtures/catastro/.

0. Comprobaciones previas, sin código de producción. Anota el resultado en
   docs/capas/catastro-edificios.md y para si alguna falla:
   - Licencia: texto oficial, atribución exigida y si permite publicar datos derivados.
   - Tamaño del fichero ATOM de Madrid y número de edificios.
   - Calidad de numberOfDwellings: nulos, ceros y si el valor es por edificio o por
     parcela (riesgo de contar dos veces).
1. Modelo Edificio (referencia catastral única, uso, num_viviendas, geom
   geography(MultiPolygon,4326), fuente, licencia, descargado_en) y migración Alembic.
2. Normalizador del GML con tests: reproyección a WGS84, nulos, duplicados y geometrías
   no válidas. Lee el fichero en streaming, sin cargarlo entero en memoria.
3. Job arq idempotente. Tests: reimportar no duplica, actualiza los cambios y retira los
   edificios que ya no aparecen; una descarga fallida o incompleta no borra datos.
4. Repositorio resumen_residencial(lat, lon, radio) con test de integración en PostGIS real.
   Un edificio cuenta entero si su centroide está dentro del radio. Casos: edificio que
   cruza el límite, sin resultados y num_viviendas nulo.
5. Bloque opcional "residencial" en GET /entorno: viviendas y edificios residenciales por
   radio, con fuente, licencia, fecha y aviso. Test de contrato con y sin el bloque.
6. Estudio de urbanizaciones, sin endpoint: aplica el criterio "parcela con varios edificios
   o muchas viviendas" a 2 o 3 barrios que yo indique. Entrega la lista para validarla a mano
   y propone en un ADR si se implementa.

Reglas:
- Catastro no se consulta en tiempo real: solo ATOM desde el worker.
- El módulo no depende de equipamientos ni cambia el núcleo de proximidad.
- num_viviendas nulo no se convierte en 0: la respuesta indica cuántos edificios no tienen dato.
- La respuesta avisa: son viviendas catastrales, no hogares ni población.
- Actualiza docs/SEGUIMIENTO.md, docs/DATOS.md y docs/CAPAS.md.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] Licencia, tamaño y calidad del dato documentados en `docs/capas/catastro-edificios.md`.
- [ ] Normalizador probado con muestra real.
- [ ] Reimportación idempotente verificada, incluida la descarga fallida.
- [ ] Bloque `residencial` con contrato en verde y sin cambios en la respuesta cuando no se pide.
- [ ] Total de viviendas contrastado con una fuente externa.
- [ ] Decisión sobre urbanizaciones registrada en un ADR.
- [ ] `docs/SEGUIMIENTO.md` actualizado.
