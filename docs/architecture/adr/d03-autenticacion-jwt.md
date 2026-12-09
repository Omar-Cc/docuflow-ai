# D03 — Sesión JWT y autorización vigente

| Campo | Registro |
|---|---|
| Identificador | D03 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D03. Decisión original de §3 del roadmap. |

## Contexto

El Word requiere inicio y cierre de sesión, control por recurso y JWT con expiración. Sus operaciones iniciales no establecen revocación individual.

## Evidencia normativa

Word §§3.1, 6, 9, 10 y 15. Roadmap §3 D03.

## Decisión

- Emitir JWT con vigencia inicial de 15 minutos desde su emisión. Mantener el token en memoria. El MVP opera sin refresh token.
- Cerrar sesión limpiando la sesión y la caché del cliente. El responsable acepta la vigencia residual de un JWT emitido para una cuenta activa hasta su expiración.
- Verificar el estado activo y los permisos vigentes del usuario en cada solicitud autenticada. Aplicar Argon2id al almacenamiento de contraseñas.

## Alternativas consideradas

Token persistente en cliente, renovación mediante refresh token o revocación individual en servidor para esta versión.

## Consecuencias positivas

La sesión tiene duración acotada y los cambios en permisos y estado activo se aplican al evaluar cada solicitud.

## Consecuencias negativas

Recargar puede requerir un nuevo inicio. El cierre cliente deja vigente un token ya emitido de una cuenta activa hasta su expiración. Consultar autorización vigente exige acceso al estado del usuario.

## Restricciones

Aplicar RBAC y propiedad del recurso según el Word y D04. El catálogo de D15 autoriza PyJWT y argon2-cffi.

## Requisitos relacionados

RF-001, RF-002, RF-033. RN-003. RNF-004, RNF-005, RNF-006.

## Unidades dependientes

IMP-002, IMP-008, IMP-009, IMP-027, IMP-031, IMP-032.

## Parámetros pendientes

IMP-002 precisa contrato de autenticación, respuestas a expiración o cuenta inactiva y alcance de limpieza de caché dentro de la decisión aprobada.

## Verificaciones requeridas

Probar expiración, limpieza cliente, desactivación, cambio de permisos, acceso cruzado y almacenamiento Argon2id. Casos previstos TC-01, TC-02 y TC-21.

## Criterios de reconsideración

Exigencia aprobada de revocación inmediata individual, renovación de sesión o un contexto de uso distinto de la demo local.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
