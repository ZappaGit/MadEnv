# Datos: modelo y consulta espacial

Estado: Fases 1 y 3 (ver [SEGUIMIENTO](SEGUIMIENTO.md)). Las fuentes y licencias de cada capa están en [CAPAS](CAPAS.md).

## Modelo `Equipamiento`

Tabla `equipamientos` (`app/models/equipamiento.py`, migración `migrations/versions/0001_crear_equipamientos.py`).

| Columna         | Tipo                        | Notas                                           |
|-----------------|-----------------------------|-------------------------------------------------|
| `id`            | integer, PK                 | autoincremental                                 |
| `categoria`     | varchar(64), índice B-tree  | p. ej. `colegio`, `centro_salud`                |
| `nombre`        | varchar(255)                |                                                 |
| `id_externo`    | varchar(64), NOT NULL       | identificador en la fuente; con `fuente`, clave única (migración 0003) |
| `geom`          | geography(Point, 4326)      | WGS84; índice GIST `ix_equipamientos_geom`      |
| `fuente`        | varchar(255)                | origen del dato (catálogo)                      |
| `licencia`      | varchar(255)                | licencia del dato de origen                     |
| `descargado_en` | timestamptz                 | fecha de descarga de la fuente                  |

Ejemplo de fila (sintética):

```
id=1, categoria='colegio', nombre='Ejemplo', geom=POINT(-3.7038 40.4168),
fuente='test', licencia='test', descargado_en=2026-12-18 00:00:00+00
```

Orden de coordenadas: **longitud, latitud** (`POINT(lon lat)`), como exige PostGIS.

## Consulta `buscar_en_radio`

`app/repositories/equipamientos.py`:

```python
buscar_en_radio(session, lat, lon, radio_m, categoria) -> list[EquipamientoCercano]
```

- Filtra por `categoria` y `ST_DWithin(geom, punto, radio_m)` sobre `geography`, que usa el índice GIST.
- Ordena por `ST_Distance` y, a igualdad, por `id`.
- Devuelve `EquipamientoCercano(id, categoria, nombre, distancia_m)`.
- Las distancias son **metros en línea recta** sobre el elipsoide (ADR 0002). No son distancias a pie.

### Precisión en el límite

`ST_DWithin` sobre `geography` no compara exactamente contra `ST_Distance`. Con un radio igual a la distancia exacta devuelve `false`; hay una discrepancia de unos 1 µm. Medido en PostGIS 16 / 3.4 con dos puntos a 333,128 m:

| radio − distancia | incluido |
|-------------------|----------|
| −0,01 m           | no       |
| 0                 | no       |
| +0,000001 m       | sí       |

Conclusión: no hay que confiar en un radio exacto. Los tests usan margen de milímetros (`+0,001 m` incluido, `−0,01 m` excluido).

### Función de proximidad

`app/services/proximity.py` → `filtrar_por_radio(candidatos, radio_m)`. Recibe candidatos que ya traen `distancia_m` calculada por PostGIS; no recalcula distancias (evita dos definiciones de distancia en el código). Filtra con límite inclusivo y ordena ascendente.

## Importación

- `app/services/normalizer.py`: convierte el feed Atom en equipamientos y cuenta cada descarte por motivo. Parser seguro (`defusedxml`).
- `app/services/importacion.py`: `importar` hace `INSERT … ON CONFLICT (fuente, id_externo) DO UPDATE`. Es idempotente.
- `app/workers/importar.py`: trabajo de arq. Descarga, normaliza e importa.
- Restricción `uq_equipamientos_fuente_id_externo (fuente, id_externo)`: es la clave de idempotencia.

## Índices

- `ix_equipamientos_geom`: `gist (geom)`.
- `ix_equipamientos_categoria`: `btree (categoria)`.
- `uq_equipamientos_fuente_id_externo`: `btree (fuente, id_externo)`, único.

Comprobación: `\d equipamientos` en el contenedor `postgis`.

## Migraciones

- Alembic en `migrations/`; URL en `app/config.py` (`DATABASE_URL`).
- `env.py` ignora las tablas de PostGIS (`spatial_ref_sys`, `tiger.*`, `topology.*`) para que el autogenerate no proponga borrarlas.
- La migración crea la extensión `postgis` si falta. El downgrade no la elimina.
- Reversible: `upgrade head` → `downgrade base` → `upgrade head` verificado.

## Pruebas

- Unitarias: `tests/unit/test_proximity.py` (sin base de datos).
- Integración: `tests/integration/` (marcador `integration`), contra el PostGIS del compose o el servicio `postgis` de CI. Cada test corre en una transacción que se revierte.
- No hay auto-skip: si no hay base de datos, los tests de integración fallan.
