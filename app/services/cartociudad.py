import httpx
from pydantic import BaseModel, TypeAdapter, ValidationError

from app.services.direcciones import (
    DireccionAnalizada,
    Ubicacion,
    analizar,
    nombre_comparable,
    normalizar,
    palabras,
)
from app.services.errores import (
    DireccionAmbigua,
    DireccionIncompleta,
    DireccionNoEncontrada,
    FueraDeMadrid,
    GeocodificadorNoDisponible,
)

URL_CANDIDATOS = "https://www.cartociudad.es/geocoder/api/geocoder/candidates"
CODIGO_MADRID = "28079"
MAX_CANDIDATOS = 5
TODO_SALVO_MUNICIPIOS = (
    "callejero,carretera,portal,toponimo,poblacion,punto_recarga_electrica,"
    "expendeduria,provincia,comunidad autonoma,ngbe"
)


class Candidato(BaseModel):
    type: str
    address: str
    tip_via: str | None = None
    muni: str | None = None
    muniCode: str | None = None  # noqa: N815 (nombre del campo en CartoCiudad)
    postalCode: str | None = None  # noqa: N815
    portalNumber: int | None = None  # noqa: N815
    extension: str | None = None
    lat: float | None = None
    lng: float | None = None


_RESPUESTA = TypeAdapter(list[Candidato])


class ClienteCartoCiudad:
    """Convierte una dirección en coordenadas.

    CartoCiudad devuelve siempre lo más parecido, sin decir si coincide. Aquí se comprueba
    que calle y número son los pedidos; lo que solo se parece se ofrece como sugerencia.
    """

    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def geocodificar(self, direccion: str) -> Ubicacion:
        pedida = analizar(direccion)
        if pedida is None:
            raise DireccionIncompleta
        if pedida.lugar and self._es_otro_municipio(pedida.lugar):
            raise FueraDeMadrid

        # Solo calle y número: el código postal o el piso empeoran la búsqueda.
        portales = [
            c
            for c in self._pedir(
                q=" ".join((*pedida.via, str(pedida.numero))), municipio_filter="Madrid"
            )
            if c.type == "portal" and c.muniCode == CODIGO_MADRID and c.lat and c.lng
        ]
        parecidos = list(dict.fromkeys(c.address for c in portales))[:MAX_CANDIDATOS]
        if pedida.lugar:
            raise DireccionNoEncontrada(parecidos)

        exactos = _elegir_letra([c for c in portales if _coincide(c, pedida)], pedida)
        if not exactos:
            raise DireccionNoEncontrada(parecidos)
        if len(exactos) > 1:
            raise DireccionAmbigua([c.address for c in exactos[:MAX_CANDIDATOS]])
        elegido = exactos[0]
        assert elegido.lat is not None and elegido.lng is not None
        return Ubicacion(direccion=elegido.address, lat=elegido.lat, lon=elegido.lng)

    def _es_otro_municipio(self, lugar: str) -> bool:
        buscado = _nombre_municipio(lugar)
        return any(
            c.type.lower() == "municipio"
            and c.muniCode != CODIGO_MADRID
            and _nombre_municipio(c.muni or "") == buscado
            for c in self._pedir(q=lugar, no_process=TODO_SALVO_MUNICIPIOS)
        )

    def _pedir(self, **parametros: str) -> list[Candidato]:
        try:
            respuesta = self._http.get(URL_CANDIDATOS, params={**parametros, "limit": "10"})
        except httpx.HTTPError as error:
            raise GeocodificadorNoDisponible from error
        if respuesta.status_code != httpx.codes.OK:
            raise GeocodificadorNoDisponible
        try:
            return _RESPUESTA.validate_json(respuesta.content)
        except ValidationError as error:
            raise GeocodificadorNoDisponible from error


def _nombre_municipio(nombre: str) -> tuple[str, ...]:
    """«Las Rozas» y «Las Rozas de Madrid» son el mismo municipio."""
    partes = nombre_comparable(palabras(normalizar(nombre)))
    return partes[:-1] if len(partes) > 1 and partes[-1] == "MADRID" else partes


def _coincide(candidato: Candidato, pedida: DireccionAnalizada) -> bool:
    if candidato.portalNumber != pedida.numero:
        return False
    if pedida.codigo_postal and candidato.postalCode != pedida.codigo_postal:
        return False
    via = palabras(normalizar(candidato.address.split(",")[0]))
    numero = str(candidato.portalNumber)
    if numero in via:
        via = via[: len(via) - 1 - via[::-1].index(numero)]
    con_tipo = nombre_comparable(via)
    tipo = nombre_comparable(palabras(normalizar(candidato.tip_via or "")))
    sin_tipo = con_tipo[len(tipo) :] if con_tipo[: len(tipo)] == tipo else con_tipo
    return nombre_comparable(pedida.via) in (con_tipo, sin_tipo)


def _elegir_letra(portales: list[Candidato], pedida: DireccionAnalizada) -> list[Candidato]:
    """Prefiere el portal con la letra pedida; si no existe, el que no tiene letra."""
    if pedida.resto:
        con_letra = [
            c for c in portales if normalizar(c.extension or "") == normalizar(pedida.resto[0])
        ]
        if con_letra:
            return con_letra
    return [c for c in portales if not c.extension] or portales
