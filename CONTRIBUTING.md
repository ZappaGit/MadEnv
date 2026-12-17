# Contribuir

## Entorno local

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; en Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Flujo TDD

1. Escribir el test que falla (rojo) y comprobar que falla por la razón esperada.
2. Implementar lo mínimo para que pase (verde).
3. Refactorizar con los tests en verde.

## Comandos

| Acción | Comando |
|---|---|
| Tests | `pytest` |
| Lint | `ruff check .` |
| Tipos | `mypy` |
| Stack local | `docker compose up -d` (requiere Docker) |

## Reglas
- Ninguna fase se cierra sin actualizar `docs/SEGUIMIENTO.md`.
- Las decisiones relevantes van en `docs/decisiones/` (un ADR por decisión).
- Los tests no llaman a la red: CartoCiudad y datos abiertos se simulan con fixtures.
