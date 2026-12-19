# ADR 0006: Caché de geocodificación en dos capas (Redis y Postgres)

**Estado:** aceptada

## Contexto
Cada dirección se resuelve con la API de CartoCiudad. Repetir la misma consulta es lento, gasta cuota del servicio externo y deja la API expuesta si el proveedor cae. La Fase 2 exige que una segunda consulta de la misma dirección no salga a la red.

Además, [ADR 0001](0001-redis-cache-y-cola.md) define Redis como caché rápida. Una caché que solo viviera en Redis se perdería al reiniciar el contenedor, y la geocodificación de una dirección no cambia con frecuencia.

## Decisión
- **Clave:** la dirección normalizada (`normalizar_direccion`: mayúsculas, sin tildes salvo la Ñ, comas y espacios colapsados).
- **Capa rápida:** Redis con TTL de 24 h (`TTL_CACHE_RAPIDA_S`), clave con prefijo `geocode:`.
- **Capa persistente:** tabla `geocode_cache` en Postgres, sin caducidad. Se consulta cuando Redis falla o no tiene la clave, y rellena Redis al acertar.
- **Solo se guardan aciertos.** Los errores del proveedor y las direcciones ambiguas, inexistentes o fuera de Madrid no se cachean, para que se vuelvan a consultar.
- **Redis caído:** se registra un aviso y la petición sigue con Postgres. Redis nunca bloquea la respuesta.

## Consecuencias
- Una dirección ya resuelta responde sin HTTP externo (test de integración con `respx`).
- Postgres puede crecer con cada dirección distinta. Por ahora no hay limpieza; el volumen previsto del MVP lo hace irrelevante.
- Si CartoCiudad cambia un portal, la caché de Postgres lo mantiene hasta que se invalide. La invalidación con versionado de caché llega en la Fase 5 (`F5-endurecimiento-aws.md`).
- Las coordenadas son las que devuelve CartoCiudad; no se recalculan.
