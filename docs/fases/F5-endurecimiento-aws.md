# Fase 5 – Endurecimiento y despliegue en AWS

**Seguimiento:** [docs/SEGUIMIENTO.md](../SEGUIMIENTO.md#fase-5--endurecimiento-y-despliegue-en-aws)
**Objetivo:** versionado `/v1`, caché de consultas, observabilidad y despliegue en AWS.

## Prompt para Claude Code

```
Lee docs/SEGUIMIENTO.md, docs/fases/F5-endurecimiento-aws.md, docs/decisiones/0003-aws-despliegue.md
y README.md. Trabaja en TDD donde haya lógica.

1. Versionado: rutas bajo /v1. Test de que /entorno sin versión ya no responde.
2. Caché de consultas con invalidación al reimportar. Test de invalidación.
3. Logs JSON a stdout y métricas básicas. Test de formato del log.
4. Infraestructura en infra/ (Terraform o CDK): RDS PostgreSQL con PostGIS, ElastiCache,
   ECS Fargate para API y worker, ALB, Secrets Manager. Validar con `terraform validate`
   o `cdk synth`; no aplicar sin mi confirmación.
5. Pipeline: build de imagen, push a ECR y despliegue. Antes de cualquier apply en AWS, pregúntame.

Reglas:
- No ejecutes terraform apply ni despliegues en AWS sin mi confirmación explícita.
- Config solo por variables de entorno; ningún secreto en el repo.
- Crea docs/DESPLIEGUE.md (variables, secretos, pasos) y docs/RUNBOOK.md (backups,
  reimportación, incidencias).
- Actualiza docs/SEGUIMIENTO.md con coste real frente al estimado.
- No hagas commit salvo que yo lo pida.
```

## Criterio de cierre
- [ ] `/v1` y caché con invalidación probados.
- [ ] Logs y métricas verificados.
- [ ] Infra validada (sin aplicar).
- [ ] `docs/DESPLIEGUE.md` y `docs/RUNBOOK.md` creados.
- [ ] Coste real anotado en `docs/SEGUIMIENTO.md`.
