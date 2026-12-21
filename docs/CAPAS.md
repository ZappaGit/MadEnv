# Capas de datos

Catálogo de las capas que alimentan la base de equipamientos: de dónde sale cada dato, con qué licencia y cómo se carga.

Cada elemento devuelto por la API lleva `fuente`, `licencia` y `descargado_en`, copiados de esta tabla en el momento de la importación.

## Capa 1: colegios (centros educativos)

| Campo | Valor |
|---|---|
| Catálogo | datos.madrid.es, dataset [300614-0 «Centros educativos en Madrid»](https://datos.madrid.es/dataset/300614-0-centros-educativos) |
| Recurso usado | GEO (feed Atom con GeoRSS): [300614-4-centros-educativos-geo](https://datos.madrid.es/dataset/300614-0-centros-educativos/resource/300614-4-centros-educativos-geo) |
| Licencia | **CC BY 4.0**, leída en la página del dataset el 2026-12-19 |
| `fuente` guardada | `datos.madrid.es - Centros educativos en Madrid (300614-0)` |
| `licencia` guardada | `CC BY 4.0` |
| Coordenadas | `geo:lat` / `geo:long`, ya en WGS84 (EPSG:4326). No hace falta reproyectar. |
| Identificador externo | `<id>` de la entrada, guardado en `id_externo` |
| Categoría de origen | URI `…/CentrosEducacion/…` del propio feed |
| Código | `app/services/capas.py` (metadatos), `app/services/normalizer.py` (filtro y validación) |

### Categorías incluidas

Un solo punto de cambio: el mapa `categorias` de `CAPA_CENTROS_EDUCATIVOS` en `app/services/capas.py`. Para añadir un tipo de centro basta con añadir su URI a ese mapa.

| URI de categoría (sufijo) | Categoría interna | Incluida |
|---|---|---|
| `ColegiosPublicos` | `colegio` | Sí |
| `ColegiosPrivadosConcertados` | `colegio` | Sí |

### Categorías excluidas en la carga de 2026-12-19

Estas entradas se descartan, con su motivo contado, y no entran en la base. Para incluirlas, añadir su URI al mapa `categorias` de `CAPA_CENTROS_EDUCATIVOS`.

| Categoría de origen | Entradas |
|---|---|
| EscuelasInfantilesPrivadasGuarderias | 430 |
| EscuelasInfantilesPublicas | 156 |
| InstitutosEnseñanzaSecundaria | 67 |
| SalasEstudioLectura | 48 |
| CentrosFormacionProfesionalPublicos | 46 |
| CentrosFormacionProfesionalPrivadosConcertados | 41 |
| CentrosEscuelasTiempoLibre | 40 |
| CentrosEducacionAdultos | 39 |
| CentrosPrivadosConcertadosEducacionEspecial | 28 |
| ConservatoriosEscuelasMusicaDanza | 28 |
| Otras (idiomas, universidades, hospitales, cultura, administración…) | 128 |
| **Total excluidas por categoría** | **1 014** |

Además, **39 entradas no tienen ninguna categoría** y se descartan con el motivo `sin_categoria`.

### Resultado de la carga de referencia (2026-12-19)

| Concepto | Número |
|---|---|
| Entradas en el feed | 1 614 |
| Equipamientos importados (`colegio`) | 561 (249 públicos y 312 concertados) |
| Descartados `categoria_no_incluida` | 1 014 |
| Descartados `sin_categoria` | 39 |
| Descartados por coordenadas no válidas, nombre vacío, id vacío o duplicado | 0 |

Los descartes por coordenadas, nombre, id o duplicado no aparecen en la carga real, pero el normalizador los cuenta y los tests los cubren con variantes sintéticas construidas a partir de entradas reales.

### Validación de coordenadas

No se reproyecta porque la fuente ya usa WGS84. El normalizador valida en cambio que cada punto:

- sea un número finito;
- esté dentro de una caja envolvente de la Comunidad de Madrid con margen (lat 40.0–41.0, lon −4.5 a −3.0).

Un punto fuera de esa caja, vacío o no numérico se descarta y se cuenta como `coordenadas_no_validas`. Si una capa futura llegara en ETRS89 (EPSG:25830), habría que añadir la reproyección en ese momento.

### Avisos sobre la fuente

- **Puede no ser exhaustiva.** Lo dice el propio catálogo en su descripción.
- **Recuento distinto del catálogo.** La descripción indica «a fecha de febrero de 2023 se encuentran más de 2100 centros inscritos». El feed descargado el 2026-12-19 tiene 1 614 entradas en total y 561 colegios tras filtrar. Ninguno de los dos números es comparable con el otro sin conocer la fecha de cada extracción.
- **No es solo colegios municipales.** El catálogo incluye centros privados y concertados. El alcance del MVP habla de «equipamientos educativos municipales»; la decisión de incluir concertados y privados se ha tomado para esta fase y está pendiente de confirmar con el usuario.

### Limitaciones de la importación

- **La importación no borra.** Un centro que desaparece del feed se queda en la base con su último `descargado_en`. Hasta que haya una purga explícita, la fecha de una fila indica la última vez que se vio en el origen, no que siga existiendo.
- **Un solo INSERT por carga.** Postgres admite como máximo 65 535 parámetros por sentencia; con 7 columnas son unas 9 300 filas. Basta para los 561 colegios, pero las capas de la fase 4 podrían superar ese límite y habrá que trocear la carga.

## Cómo se carga

```bash
docker compose up -d                      # levanta api, worker, postgis y redis
python -m app.workers.encolar             # encola la importación en el worker
```

La importación es idempotente: se hace `INSERT … ON CONFLICT (fuente, id_externo) DO UPDATE`. Reimportar la misma carga no duplica filas y actualiza los nombres y fechas que hayan cambiado en el origen.

## Capas de la fase 4

Cada capa tiene su ficha en [docs/capas/](capas/) con origen, campos, licencia, frecuencia y recuentos del feed. La clave de cada capa es la que usa `python -m app.workers.encolar <clave>` y el registro `CAPAS` de `app/services/capas.py`.

| Clave | Categorías internas | Catálogo | Licencia | Ficha |
|---|---|---|---|---|
| `centros_salud` | `centro_salud` | 212769-0 | CC BY 4.0 | [centros-salud](capas/centros-salud.md) |
| `zonas_verdes` | `zona_verde` | 200761-0 | CC BY 4.0 | [zonas-verdes](capas/zonas-verdes.md) |
| `pois` | `museo`, `monumento` | 201132-0 | CC BY 4.0 | [pois](capas/pois.md) |
| `estaciones_bicimad` | `estacion_bicimad` | 208327-0 | CC BY 4.0 | [estaciones-bicimad](capas/estaciones-bicimad.md) |
| `aparcabicis` | `aparcabicis` | 205099-0 | CC BY 4.0 | [aparcabicis](capas/aparcabicis.md) |
| `biciparks_emt` | `bicipark_emt` | EMT 526874-0 | EMT (atribución) | [biciparks-emt](capas/biciparks-emt.md) |
| `paradas_emt` | `parada_emt` | EMT 900023-0 | EMT (atribución) | [paradas-emt](capas/paradas-emt.md) |
| `aparcamientos_emt` | `aparcamiento_emt` | EMT 900033-0 | EMT (atribución) | [aparcamientos-emt](capas/aparcamientos-emt.md) |

**Transporte (tarea 4.4).** Se importan BiciMAD, aparcabicis municipales, biciparks de EMT y paradas de EMT. Pendiente: Metro y Cercanías. No están en datos.madrid.es; el CRTM publica datos con una licencia de compartir igual que aún no está confirmada para este uso. Las fuentes EMT se publican con atribución obligatoria: ver cada ficha.