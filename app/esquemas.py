"""Formato de las respuestas de la API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

AVISOS = [
    "Las distancias son en línea recta, no a pie.",
    "Es proximidad, no un ranking: los criterios de admisión escolar son públicos y regulados.",
]


class RespuestaUbicacion(BaseModel):
    direccion: str
    lat: float
    lon: float
    fuente: str = "CartoCiudad (IGN)"


class RespuestaError(BaseModel):
    codigo: str
    mensaje: str
    sugerencia: str
    candidatos: list[str]


class RespuestaElemento(BaseModel):
    nombre: str
    tipo: str | None
    distancia_m: float
    fuente: str
    licencia: str
    descargado_en: datetime


class RespuestaCategoria(BaseModel):
    categoria: str
    disponible: bool
    totales: dict[int, int]
    elementos: list[RespuestaElemento]


class RespuestaEntorno(BaseModel):
    ubicacion: RespuestaUbicacion
    avisos: list[str]
    categorias: list[RespuestaCategoria]

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "ubicacion": {
                        "direccion": "CALLE ALCALA 50, Madrid",
                        "lat": 40.41938,
                        "lon": -3.69158,
                        "fuente": "CartoCiudad (IGN)",
                    },
                    "avisos": [*AVISOS],
                    "categorias": [
                        {
                            "categoria": "educacion",
                            "disponible": True,
                            "totales": {"500": 1, "1000": 1},
                            "elementos": [
                                {
                                    "nombre": "Colegio de ejemplo",
                                    "tipo": "Colegio público",
                                    "distancia_m": 320.5,
                                    "fuente": "Ayuntamiento de Madrid",
                                    "licencia": "CC BY 4.0",
                                    "descargado_en": "2026-12-29T00:00:00Z",
                                }
                            ],
                        }
                    ],
                }
            ]
        }
    )
