# ADR 0006: Exigir coincidencia de calle y número al geocodificar

**Estado:** aceptada

## Contexto
CartoCiudad devuelve siempre lo más parecido y ya no informa del grado de coincidencia (`state` vale siempre 0). Comprobado el 2026-12-28 con el servicio real:

- «Alcalá 50» sin filtro de municipio devuelve primero un portal de Ceuta.
- «Alcalá 99999» llega a devolver los números 1 a 6.
- «Alcalá 50, 28014 Madrid» devuelve el número 250: el código postal o el piso empeoran la búsqueda.

Aceptar el primer resultado daría el entorno de otro sitio sin avisar.

## Decisión
- Enviar solo calle y número, con `municipio_filter=Madrid`.
- Aceptar un portal solo si coinciden calle (sin contar tildes ni «de», «la»…), número y, si se indica, código postal.
- Ofrecer lo que solo se parece como candidato en el error, nunca como resultado.
- Si tras el número aparece un lugar, comprobar con una segunda petición si es otro municipio. Si no se reconoce, rechazar la dirección en vez de ignorarlo.
- Ignorar piso y puerta. Si se pide una letra de portal que no existe, usar el portal sin letra.

## Consecuencias
- Un nombre incompleto se rechaza con sugerencias: «Sainz de Baranda 50» no basta para «Alcalde Sainz de Baranda».
- Un barrio tras el número también se rechaza, porque CartoCiudad no lo reconoce como municipio.
- Un portal que falta en CartoCiudad no se puede resolver (por ejemplo, «Plaza Mayor 5»).
