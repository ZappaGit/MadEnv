from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.api.errores import RESPUESTAS_CLAVE
from app.api.seguridad import exigir_clave_api
from app.services.capas import CAPAS, categorias_de_capa

router = APIRouter(dependencies=[Depends(exigir_clave_api)])


class CapaRespuesta(BaseModel):
    clave: str = Field(description="Identificador de la capa.")
    fuente: str = Field(description="Catálogo de origen del dato.")
    licencia: str = Field(description="Licencia del dato de origen.")
    categorias: list[str] = Field(
        description="Categorías que devuelve buscar_entorno y acepta su parámetro `categorias`."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "clave": "centros_educativos",
                    "fuente": "datos.madrid.es - Centros educativos en Madrid (300614-0)",
                    "licencia": "CC BY 4.0",
                    "categorias": ["colegio"],
                }
            ]
        }
    )


@router.get(
    "/capas",
    response_model=list[CapaRespuesta],
    responses=RESPUESTAS_CLAVE,
    operation_id="listar_capas",
    summary="Capas de datos disponibles",
    description=(
        "Usar antes de buscar_entorno para saber qué categorías existen, de qué fuente "
        "procede cada una y con qué licencia. Los valores de `categorias` salen de aquí."
    ),
)
def listar_capas() -> list[CapaRespuesta]:
    return [
        CapaRespuesta(
            clave=clave,
            fuente=capa.fuente,
            licencia=capa.licencia,
            categorias=sorted(categorias_de_capa(capa)),
        )
        for clave, capa in CAPAS.items()
    ]
