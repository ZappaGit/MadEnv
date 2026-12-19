# Geocodificación

Convierte una dirección de Madrid en coordenadas con la API de candidatos de CartoCiudad.

**Endpoint:** `GET /geocodificar?direccion=...`
**Decisiones:** [ADR 0006](decisiones/0006-cache-geocodificacion.md) (caché en dos capas).

## Flujo

1. Se normaliza la dirección (`app/services/direcciones.py`). Es también la clave de caché.
2. Si Redis o Postgres tienen la clave, se devuelve sin llamar a CartoCiudad.
3. Si no, se consulta `https://www.cartociudad.es/geocoder/api/geocoder/candidates?q=...` con timeout de 5 s.
4. La lista de candidatos se clasifica (`clasificar_candidatos`), sin filtrar por municipio en la petición.
5. Un acierto se guarda en Redis y en Postgres. Un error no se guarda.

## Clasificación de candidatos

Se evalúa en este orden:

| Resultado | Condición |
|---|---|
| inexistente | La lista está vacía. |
| fuera de Madrid | Hay candidatos, pero ninguno tiene `muniCode` 28079 (Madrid). |
| acierto | Exactamente un candidato de Madrid, de tipo `portal`, cuyo nombre y número coinciden con la consulta. |
| ambigua | Hay candidatos de Madrid, pero ninguno o más de uno coincide (p. ej. calle sin número, o portal no encontrado). |

Para comparar se quita el sufijo «MADRID» y el tipo de vía inicial. El tipo se compara solo si el usuario lo escribe, y las abreviaturas se igualan (`C/`, `C.` → CALLE; `AV`, `AVDA` → AVENIDA; `PZA` → PLAZA; `CTRA` → CARRETERA; `URB` → URBANIZACION).

| Consulta | Candidatos de Madrid con ese nombre y número | Resultado |
|---|---|---|
| `calle mayor 1 madrid` | CALLE MAYOR 1 | acierto |
| `Mayor 1` | CALLE MAYOR 1 y PLAZA MAYOR 1 | ambigua (no se puede elegir sin el tipo de vía) |
| `calle mayor 1` | CALLE MAYOR 1 (no PLAZA MAYOR 1) | acierto |
| `C/ Mayor 1 Madrid` | CALLE MAYOR 1 | acierto |
| `Gran Vía 1` | CALLE GRAN VIA 1 (las avenidas tienen otro nombre) | acierto |

Las letras de sufijo como «B», «C» o «D» forman parte del nombre: «MAYOR 1 B» no coincide con «MAYOR 1». Contar portales de Madrid sin comparar el nombre daría falsas ambigüedades.

## Mapa de errores

Todas las respuestas de error tienen el mismo cuerpo:

```json
{
  "codigo": "direccion_ambigua",
  "mensaje": "La dirección no identifica un único portal de Madrid.",
  "sugerencia": "Indique el número de portal o elija una de las direcciones sugeridas.",
  "candidatos": [{"direccion": "CALLE MAYOR, Madrid", "tipo": "callejero"}]
}
```

| HTTP | `codigo` | Cuándo | `sugerencia` | `candidatos` |
|---|---|---|---|---|
| 200 | — | Acierto. | — | — |
| 422 | `direccion_no_encontrada` | CartoCiudad no devuelve ningún candidato. | Revisar la escritura de la vía y el número. | `[]` |
| 422 | `fuera_de_madrid` | Hay candidatos, todos fuera del municipio de Madrid. | `null` | `[]` |
| 422 | `direccion_ambigua` | Candidatos de Madrid sin un portal exacto único. Máximo 5 candidatos. | Indicar el número o elegir una sugerencia. | Candidatos de Madrid (`direccion`, `tipo`). |
| 422 | `parametro_no_valido` | `direccion` vacía o de más de 200 caracteres (en `/geocodificar` y `/entorno`). | Revisar los parámetros enviados. | `[]` |
| 502 | `proveedor_no_disponible` | Timeout, error de conexión, 5xx, JSON inválido o candidato incompleto. | `null` | `[]` |


## Caché

Ver [ADR 0006](decisiones/0006-cache-geocodificacion.md). En resumen: Redis (TTL 24 h) delante de la tabla `geocode_cache`, sin caducidad, que se crea con la migración `0002`.

## Datos de prueba

Las fixtures de `tests/fixtures/cartociudad/` son respuestas reales de la API de candidatos, capturadas el 2026-12-19 con `curl`. Los tests no llaman a la red: usan `respx`.

| Fixture | Caso |
|---|---|
| `calle_mayor_1_madrid.json` | Acierto con varios portales parecidos. |
| `calle_mayor_sin_numero.json` | Ambigua: calle sin número. |
| `sin_resultados.json` | Inexistente (`[]`). |
| `calle_mayor_1_getafe.json` | Fuera de Madrid. |
| `mayor_1_madrid_sin_via.json` | Consulta sin tipo de vía que coincide con CALLE y PLAZA (ambigua). |
| `gran_via_1_madrid.json` | Consulta sin tipo de vía con avenidas de nombre parecido. |

Los casos de timeout, 5xx y JSON inválido se simulan en el propio test.

Referencia de campos: [IDEESpain/Cartociudad](https://github.com/IDEESpain/Cartociudad) (README). El README no documenta los códigos de error ni la forma exacta de una lista vacía; esos casos se han comprobado con las capturas.
