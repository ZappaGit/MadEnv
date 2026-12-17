# ADR 0002: PostGIS con tipo geography para distancias

**Estado:** aceptada

## Contexto
Los radios (500 m, 1 km) deben ser distancias reales en metros.

## Decisión
Guardar las geometrías como `geography(Point, 4326)` con índice GIST y consultar con `ST_DWithin` y `ST_Distance`.

## Consecuencias
- Distancias en metros sobre el elipsoide, sin reproyectar a mano.
- Las distancias son en línea recta, no a pie. La respuesta debe indicarlo.
