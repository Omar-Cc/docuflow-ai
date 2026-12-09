# Despliegue local y perfiles Docker Compose (`IMP-007` / `IMP-033`)

- **Estado:** Punto de entrada preparado en `IMP-004` (sin `compose.yaml` ni Dockerfiles aún).
- **Unidades responsables:** `IMP-007` (Compose base y CI temprana) e `IMP-033` (despliegue reproducible, hardening y publicación GHCR).
- **Principios obligatorios ([environment-contract.md](../docs/contracts/environment-contract.md)):**
  - Exponer servicios administrativos únicamente en `127.0.0.1` (loopback).
  - Volúmenes independientes para SQLite, custodia documental y n8n.
  - Inyectar únicamente las variables requeridas por cada servicio (nunca pasar `.env` completo a todos los contenedores; `RESEND_API_KEY` exclusiva de n8n).
  - Incluir `THIRD_PARTY_NOTICES.md` y el texto GNU AGPL v3 en la imagen backend antes de cualquier distribución (`GATE-01` / D10).
  - Publicación en GHCR diferida a `IMP-007`/`IMP-033` usando `GITHUB_TOKEN` con permisos mínimos.
