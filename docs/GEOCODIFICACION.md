# Geocodificación

`GET /geocodificar?direccion=` convierte una dirección de Madrid capital en coordenadas WGS84 con [CartoCiudad](https://www.cartociudad.es). Criterio de coincidencia: [ADR 0006](decisiones/0006-coincidencia-exacta-geocodificacion.md).

```json
{"direccion": "CALLE ALCALA 50, Madrid", "lat": 40.41938, "lon": -3.69158, "fuente": "CartoCiudad (IGN)"}
```

## Mapa de errores

| Caso | HTTP | `codigo` |
|---|---|---|
| Falta la calle o el número | 422 | `direccion_incompleta` |
| Varias vías con ese nombre y número | 422 | `direccion_ambigua` |
| No existe, o solo hay parecidas | 422 | `direccion_no_encontrada` |
| Es de otro municipio | 422 | `fuera_de_madrid` |
| CartoCiudad no responde, tarda más de 5 s o devuelve algo inesperado | 502 | `geocodificador_no_disponible` |

Todos incluyen `mensaje`, `sugerencia` y `candidatos` (lista que puede estar vacía).

Excepción: si falta el parámetro o supera los 200 caracteres, responde FastAPI con su propio formato 422. Se unificará en la Fase 4b.

## Caché

1. **Redis**, caché rápida: 24 horas.
2. **Postgres** (`geocode_cache`), persistente y sin caducidad.

- La clave es la dirección normalizada: mayúsculas, sin tildes y con espacios uniformes. La Ñ se conserva.
- Si Redis falla, se sigue con Postgres. El cliente no reintenta y espera 0,5 s como máximo por operación.
- Los errores no se guardan, así que una dirección inexistente vuelve a consultar CartoCiudad.
- La clave conserva lo que se escribió, incluidos piso y puerta. Hay que decidir si eso es aceptable antes de publicar el servicio.

## Tests

Usan respuestas reales de CartoCiudad guardadas en `tests/fixtures/cartociudad/` (2026-12-28). Ninguno sale a la red.
