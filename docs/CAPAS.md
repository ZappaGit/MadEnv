# Capas

Catálogo de los datos que importa MadEnv. Se define en `app/capas.py`.

| Capa | Categoría | Fuente | Licencia | Actualización de la fuente |
|---|---|---|---|---|
| `centros-educativos` | `educacion` | [Centros educativos en Madrid](https://datos.madrid.es/dataset/300614-0-centros-educativos), Ayuntamiento de Madrid | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.es) | Diaria |

Licencia y frecuencia comprobadas en los metadatos del portal el 2026-12-29.

## `centros-educativos`

- **Contenido:** colegios públicos, concertados y privados, escuelas infantiles, institutos, formación profesional, educación de adultos y educación especial. El portal advierte de que la relación puede no ser exhaustiva.
- **Volumen (2026-12-29):** 1.621 registros en la fuente y 1.402 importados.
- **Campos usados:** `id`, `title`, `@type` y `location`.

### Qué se descarta

| Motivo | Registros |
|---|---|
| No es un centro educativo: salas de estudio, hospitales, parques, universidades, escuelas de música, oficinas… | 216 |
| Sin coordenadas, o fuera de Madrid | 3 |

- Se conservan los de la rama `CentrosEducacion` de la fuente.
- 40 registros llegan sin tipo. Solo se aceptan si el nombre empieza por «Colegio» o «Escuela Infantil», y se devuelven con `tipo` nulo.

### Limitaciones de la fuente

- **Las coordenadas X/Y no son fiables.** En 210 centros difieren de la latitud y longitud, casi siempre unos 235 m, el desfase entre ED50 y ETRS89. Contrastados 24 de ellos con CartoCiudad, en los 20 que se pudieron resolver la latitud y longitud eran las correctas. Por eso se usan esas y no se reproyecta nada.
- Cada centro tiene un solo tipo. Un instituto con formación profesional puede figurar solo como «Formación profesional pública».
- La fuente agrupa privados y concertados, así que no se pueden distinguir.

## Importación

| Acción | Comando |
|---|---|
| Importar todo | `python -m app.workers.importar` |
| Importar una capa | `python -m app.workers.importar centros-educativos` |
| Worker programado | `arq app.workers.importar.WorkerSettings` (incluido en Compose) |

- El worker importa al arrancar y cada día a las 04:17, hora del contenedor (UTC por defecto).
- Reimportar no duplica: actualiza por capa e identificador, y retira lo que ya no está en la fuente.
- Si la descarga falla, cambia de formato o trae menos de la mitad de lo guardado, no se modifica nada y queda en el log.

## Añadir una capa

1. Registrarla en `CAPAS` (`app/capas.py`), con su licencia comprobada.
2. Escribir su normalizador, con tests sobre una muestra real, y añadirlo a `NORMALIZADORES` (`app/workers/importar.py`).
3. Documentarla aquí.
