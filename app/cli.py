import argparse
import sys
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.db import get_engine
from app.services.claves_api import crear_clave


def ejecutar(argumentos: Sequence[str], sesion: Session) -> str:
    """Ejecuta un comando y devuelve lo que debe imprimirse. Separado de `main` para probarlo."""
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    subcomandos = parser.add_subparsers(dest="orden", required=True)
    crear = subcomandos.add_parser(
        "crear-clave",
        help="Crea una clave de API para un cliente. Se muestra una sola vez.",
    )
    crear.add_argument("cliente", help="Nombre del cliente: agente o integración.")
    args = parser.parse_args(argumentos)
    clave = crear_clave(sesion, args.cliente)
    sesion.commit()
    return f"{clave}\n"


def main(argumentos: Sequence[str] | None = None) -> int:
    with Session(get_engine()) as sesion:
        sys.stdout.write(ejecutar(sys.argv[1:] if argumentos is None else argumentos, sesion))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
