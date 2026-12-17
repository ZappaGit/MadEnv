# ADR 0001: Redis para caché y cola de jobs

**Estado:** aceptada

## Contexto
Hace falta caché de geocodificación y de consultas, y una cola para importar capas en segundo plano.

## Decisión
Usar Redis para ambas cosas, con arq como cola de jobs (worker separado).

## Consecuencias
- Un servicio más en Compose y en AWS (ElastiCache).
- La caché de geocodificación es persistente en Postgres (`geocode_cache`) además de Redis, para no repetir llamadas a CartoCiudad tras reinicios.
