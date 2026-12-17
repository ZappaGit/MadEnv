# Fase 4 – Más capas

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-4--más-capas)
**Objetivo:** añadir centros de salud, zonas verdes y POIs, y después transporte, sin cambiar el núcleo.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F4-mas-capas.md y docs/CAPAS.md.
Trabaja en TDD. Una capa cada vez, completa antes de pasar a la siguiente.

Para cada capa nueva:
1. Tests del normalizador con muestra real en tests/fixtures/capas/.
2. Implementación del normalizador y registro en el catálogo de capas.
3. Test de que GET /entorno?categorias=... devuelve solo esa categoría.
4. Ficha en docs/capas/<nombre>.md: origen, campos, licencia, frecuencia de actualización.

Reglas:
- Sin cambios en el núcleo de proximidad; si hace falta, primero un ADR.
- Transporte (EMT, Metro, BiciMAD) solo al final y tras confirmar su licencia.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] Cada capa con normalizador, test y ficha.
- [ ] Parámetro `categorias` y `radio` probados.
- [ ] `docs/SEGUIMIENTO.md` actualizado con una fila por capa.
