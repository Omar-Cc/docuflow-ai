# D08 — Topología SQLite y recuperación

| Campo | Registro |
|---|---|
| Identificador | D08 |
| Estado | Aprobado |
| Fecha de aprobación | 2026-12-09, America/Lima |
| Autoridad de aprobación | Responsable del proyecto DocuFlow AI |
| Evidencia de aprobación | Instrucción expresa de IMP-001.3 §2 D08. Decisión original de §3 del roadmap. |

## Contexto

SQLite se ejecuta dentro del backend. El portal legacy y los archivos requieren persistencia local. Las tareas y los accesos API deben conservarse de forma consistente tras reinicio.

## Evidencia normativa

Word §§4, 10, 11, 15 y 16, figura 1. Roadmap §3 D08 y fichas IMP-005 e IMP-013.

## Decisión

- Ejecutar un proceso Uvicorn con ejecutor interno secuencial. Usar SQLAlchemy y Alembic, claves foráneas habilitadas, transacciones breves y volúmenes persistentes independientes.
- Mantener las operaciones de red fuera de las transacciones SQLite.
- Empezar con el modo de diario tradicional. Condicionar WAL a la verificación de la versión SQLite efectiva, compatibilidad del volumen, concurrencia y recuperación.

## Alternativas consideradas

Múltiples procesos trabajadores, WAL por defecto o servicios externos de mensajería.

## Consecuencias positivas

La topología limita la coordinación inicial y permite que D02 y D07 compartan límites transaccionales verificables.

## Consecuencias negativas

El ejecutor secuencial acota el rendimiento y SQLite exige verificar contención, reinicios y consistencia entre metadatos y archivos.

## Restricciones

El alcance excluye Redis, Celery, RabbitMQ y otros servicios de mensajería. Mantener volúmenes independientes y restaurables.

## Requisitos relacionados

RNF-008, RNF-009, RNF-010, RNF-011, RNF-018. RN-020.

## Unidades dependientes

IMP-002, IMP-003, IMP-005, IMP-007, IMP-011, IMP-013, IMP-019, IMP-022, IMP-024, IMP-031, IMP-033.

## Parámetros pendientes

IMP-002 define migraciones, límite transaccional y persistencia de tareas. La configuración se resolverá con la versión efectiva y pruebas de recuperación.

## Verificaciones requeridas

IMP-003 registra capacidades y versiones observadas. Si se evalúa habilitar WAL, comprobar además el volumen real, la concurrencia y la recuperación del despliegue antes de activarlo. Caso previsto TC-23.

## Criterios de reconsideración

Incumplimiento medido de capacidad o recuperación. La activación de WAL requiere las verificaciones anteriores.

## Referencias documentales

- [Especificación funcional y técnica](../../source/Info%20del%20proyecto.docx).
- [Roadmap preservado](../../roadmap/master-development-roadmap.md).
- [Baseline consolidado](../../domain/imp-001-baseline.md) y [ajustes complementarios](../imp-001-ajustes-roadmap.md).
- [Matriz y evidencia de aprobación](README.md).
