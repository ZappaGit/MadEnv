# Datos

Modelo y consulta espacial. Decisión de base: [ADR 0002](decisiones/0002-postgis-geography.md).

## Tabla `equipamientos`

| Columna | Tipo | Notas |
|---|---|---|
| `id` | `integer` | Clave primaria interna |
| `categoria` | `text` | Texto libre por ahora; el catálogo llega con `CAPAS.md` (Fase 3) |
| `nombre` | `text` | |
| `geom` | `geography(Point, 4326)` | WGS84, índice GIST `ix_equipamientos_geom` |
| `fuente` | `text` | |
| `licencia` | `text` | |
| `descargado_en` | `timestamptz` | Fecha de descarga de la fuente |

Todas las columnas son obligatorias: no se puede guardar un equipamiento sin fuente, licencia y fecha.

La Fase 3 tendrá que añadir el identificador externo de la fuente para que la importación sea idempotente.

## Tabla `geocode_cache`

Direcciones ya resueltas: `clave` (dirección normalizada, clave primaria), `direccion`, `lat`, `lon` y `actualizado_en`. Uso en [GEOCODIFICACION.md](GEOCODIFICACION.md).

## Consulta por radio

`buscar_en_radio(sesion, lat, lon, radio_m, categoria=None)`, en `app/repositories/equipamientos.py`.

- Devuelve una lista de `Cercano(elemento, distancia_m)`, de más cerca a más lejos. A igual distancia, ordena por `id`.
- Las distancias son metros **en línea recta**, no a pie.
- El límite del radio está incluido.
- Sin `categoria` devuelve todas.
- Un radio que no sea un número positivo lanza `ValueError`.

`dentro_del_radio(cercanos, radio_m)`, en `app/services/proximity.py`, aplica el mismo criterio en memoria. Sirve para obtener el radio de 500 m a partir de la consulta de 1 km, sin volver a la base de datos.

## Migraciones

| Acción | Comando |
|---|---|
| Aplicar | `alembic upgrade head` |
| Revertir la última | `alembic downgrade -1` |
| Crear una desde el modelo | `alembic revision --autogenerate -m "descripcion"` |
| Comprobar que modelo y migraciones coinciden | `alembic check` |

- Usan `DATABASE_URL`; por defecto, el PostGIS de Compose en `localhost:5432`.
- Alembic solo trabaja con el esquema `public`. La imagen de PostGIS añade el esquema `tiger` al `search_path` y, sin esa restricción, `--autogenerate` propondría borrar sus tablas.
- Revertir la primera migración borra la tabla, pero conserva la extensión `postgis`.
