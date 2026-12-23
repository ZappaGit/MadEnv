# ADR 0005: Datos residenciales de Catastro dentro de MadEnv

**Estado:** aceptada (la importación queda condicionada a las comprobaciones previas de la Fase 4c)

## Contexto
Interesa añadir contexto residencial a la respuesta: número de viviendas y, si es viable, de urbanizaciones alrededor de una dirección. Había que decidir si va en MadEnv o en un servicio nuevo.

- Catastro publica los edificios INSPIRE en ficheros ATOM por municipio, actualizados dos veces al año. El campo `numberOfDwellings` indica los inmuebles destinados a vivienda.
- El WFS de Catastro no es adecuado para descargas masivas.
- No se ha encontrado un conjunto de datos abierto que delimite las urbanizaciones de Madrid.
- MadEnv ya prevé PostGIS, geocodificación, worker de importación y trazabilidad de fuente y licencia.

## Decisión
- Incluirlo en MadEnv como módulo separado, en la Fase 4c y después de la Fase 3. No se crea un servicio nuevo.
- Importar el ATOM con el worker. No se consulta Catastro en cada petición.
- Usar una tabla propia `edificios`, no `equipamientos`: son polígonos con atributos y se agregan, no se listan por cercanía.
- Exponerlo como bloque opcional `residencial` en `GET /entorno`.
- Tratar las urbanizaciones como estudio previo. Si se publican, será como «conjuntos residenciales estimados».

## Alternativas descartadas
- **Servicio nuevo:** duplica despliegue, base de datos y geocodificación sin otro consumidor que lo justifique.
- **Reutilizar `equipamientos`:** mezcla puntos de interés con edificios y complica el núcleo de proximidad.
- **Consultar el WFS en tiempo real:** añade latencia y dependencia de un tercero en cada petición.

## Consecuencias
- La tabla `edificios` será bastante mayor que las capas de equipamientos. Su tamaño se mide antes de importar, porque puede afectar al coste de RDS (Fase 5).
- La geometría es `geography(MultiPolygon, 4326)`, una ampliación del [ADR 0002](0002-postgis-geography.md), que solo contempla puntos.
- La respuesta debe avisar de que son viviendas catastrales, no hogares ni población.
- El módulo no depende de `equipamientos`, para poder extraerlo más adelante.

## Cuándo revisarla
- Otro proyecto necesita los datos de Catastro sin MadEnv.
- Se amplía la cobertura a toda España.
- Se piden consultas propias de Catastro (parcelas, antigüedad, superficies).

## Fuentes
- [Servicios INSPIRE de Catastro](https://www.catastro.hacienda.gob.es/webinspire/)
- [Conjunto de datos de edificios, DG del Catastro (JIIDE 2017)](https://www.idee.es/resources/presentaciones/JIIDE17/Apresentacoes_JIIDE2017_Conjunto_datos_edificios_BU_en_la_Direccion_General_del_Catastro_Pablo_Gomez_Dominguez.pdf)
- [Uso de Catastro INSPIRE, Universitat de València e Ivie](https://www.uv.es/goerlich/Ivie/CatastroINSPIRE.html)
