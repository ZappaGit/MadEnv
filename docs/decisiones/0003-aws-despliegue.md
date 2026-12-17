# ADR 0003: Despliegue en AWS

**Estado:** aceptada (la elección entre opciones A/B/C de coste queda pendiente)

## Contexto
El servicio se desplegará en AWS. Debe ser reproducible y no requerir cambios de arquitectura de aplicación.

## Decisión
Misma imagen Docker para API y worker. En AWS: RDS PostgreSQL con PostGIS, ElastiCache, ECS Fargate tras un ALB, secretos en Secrets Manager, IaC en `infra/`. Config solo por variables de entorno.

## Consecuencias
- Aplicación sin estado ni ficheros locales.
- Coste fijo mensual por RDS, ElastiCache y ALB.
