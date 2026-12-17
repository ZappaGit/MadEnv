# Fase 4b – Acceso para agentes (B2A)

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-4b--acceso-para-agentes-b2a)
**Objetivo:** que agentes de IA (Claude, agentes propios, n8n) consulten el servicio por MCP y OpenAPI.
**Requisito:** MVP estable (Fase 3).

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F4b-agentes-mcp.md y docs/AGENTES.md si existe.
Trabaja en TDD.

1. OpenAPI apto para agentes: operationId claros, descripciones de cuándo usar cada
   endpoint, ejemplos, errores con campo "sugerencia". Publicar /openapi.json y /llms.txt.
   Test que valida que cada error tiene "sugerencia".
2. Servidor MCP en app/mcp/ (FastMCP, Streamable HTTP, montado en /mcp) con herramientas
   buscar_entorno, listar_capas y geocodificar. Tests de contrato con un cliente MCP.
3. API keys por cliente (hash en BD) y rate limit por clave en Redis. Tests de rechazo
   sin clave y de límite superado.

Reglas:
- La API REST sigue siendo la única fuente de verdad: MCP solo delega en ella.
- Respuestas compactas: límite de resultados y campos opcionales.
- Crea docs/AGENTES.md (conexión MCP, ejemplos de uso, límites).
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] OpenAPI publicado y validado.
- [ ] Herramientas MCP con tests de contrato en verde.
- [ ] API keys y rate limit probados.
- [ ] `docs/AGENTES.md` creado.
- [ ] `docs/SEGUIMIENTO.md` actualizado.
