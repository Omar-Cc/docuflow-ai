## 10. Ruta crítica

Sin estimaciones verificadas de esfuerzo, no es posible calcular una ruta crítica CPM ni duración total fiable. La siguiente es la **cadena lógica de bloqueo** para demostrar el flujo real, con dependencias explícitas, no un cálculo de horas:

- IMP-001 → 002 → 004 → 005 → 008 → 010 → 011 → 013 → 014 → 015/016 → 017 → 019 → 022 → 023 → 032 → 033 → 034 → 035.
- Rama igualmente necesaria de UI: 004 → 006 → 009 → 012 → 018 → 020 → 026 → 032.
- Rama de notificaciones: 019 y 022 → 024 → 025 → 032 (en ejecución, registro confirmado procede de 023).
- Rama de observabilidad: 017, 022 y 024 → 029 → 030 → 032. Administración: 008/010 → 027 → 028 → 032.
- Preflight IMP-003 bloquea pruebas reales 014/023/025; CI base IMP-007 bloquea portal 021 y release; portal 021 es prerrequisito de 023; hardening 031 debe preceder la validación final.

Dependencias de fases y bloques: las interconexiones de unidades en §9 definen el DAG; la dependencia de un bloque Bx es la unión de dependencias externas de sus unidades. Cada gate verifica el cierre de la fase, con integración de las ramas anticipadas cuando aplique. No se necesita esperar PH-04 para construir el formulario legacy (021) ni PH-05 para preparar el esqueleto de Grafana; sí para demostrar métricas de operaciones completas.

