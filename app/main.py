from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.api.entorno import router as entorno_router
from app.api.errores import manejar_error_geocodificacion, manejar_parametro_no_valido
from app.api.geocodificacion import router as geocodificacion_router
from app.services.geocoder import ErrorGeocodificacion

app = FastAPI(title="MadEnv", version="0.1.0")
app.include_router(geocodificacion_router)
app.include_router(entorno_router)
app.add_exception_handler(ErrorGeocodificacion, manejar_error_geocodificacion)
app.add_exception_handler(RequestValidationError, manejar_parametro_no_valido)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
