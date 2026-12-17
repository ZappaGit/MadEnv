# Fase 2 – Geocodificación

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-2--geocodificación)
**Objetivo:** convertir una dirección de Madrid en coordenadas con CartoCiudad, con caché persistente y errores claros.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F2-geocodificacion.md y el README (principios).
Trabaja en TDD. Ningún test llama a la red real: usa respx y fixtures en tests/fixtures/cartociudad/.

1. Tests del cliente CartoCiudad con fixtures: dirección válida, ambigua (varios candidatos),
   inexistente, fuera de Madrid, timeout y 5xx. Luego la implementación en app/services/geocoder.py.
2. Caché persistente: tabla geocode_cache en Postgres (clave normalizada de la dirección).
   Test: la segunda llamada no sale a la red. Redis como caché rápida delante, con test propio.
3. Mapeo de errores: ambigua o inexistente -> 422 con campo "sugerencia" y candidatos;
   fuera de Madrid -> 422; error de CartoCiudad -> 502. Test de cada código.

Reglas:
- Normaliza la dirección (mayúsculas, espacios, tildes) antes de buscar en caché.
- Actualiza docs/SEGUIMIENTO.md y documenta el mapa de errores en docs/GEOCODIFICACION.md.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] Tests de cada caso de CartoCiudad en verde, sin red.
- [ ] Segunda llamada verificada sin petición HTTP.
- [ ] Mapa de errores documentado y probado.
- [ ] `docs/SEGUIMIENTO.md` actualizado.
