# Portal Legacy Independiente — SIGA-Doc (`IMP-021`)

Portal administrativo clásico independiente construido como destino real de interfaz gráfica para el robot atendido **UiPath (`IMP-023`)**, conforme a `IMP-021`, `ADR D05` y [rpa-contract.md](../docs/contracts/rpa-contract.md).

## Garantías de arquitectura y seguridad

- **Persistencia 100% independiente:** SQLite propio en `/data/legacy_portal.db` montado en el volumen exclusivo `docuflow_legacy_data`. **Jamás** accede a `docuflow.db` ni a los volúmenes de DocuFlow AI.
- **Unicidad estricta:** Restricción `UNIQUE(expedient_code)` y `UNIQUE(external_code)` en SQLite; un intento duplicado **nunca** crea un segundo registro y devuelve el código externo original (`confirm-status=DUPLICATE`) para conciliación segura.
- **Interacción exclusivamente visual:** No expone ninguna API pública JSON de creación o consulta que sustituya la automatización visual de UiPath. Únicamente sirve páginas/formularios HTML clásicos (`GET /`, `POST /register`) y `GET /health` para el healthcheck del contenedor.
- **Compatibilidad total con `DF-01` y `DF-02`:** Consume los campos del `RpaClaim.snapshot` congelado (`expedientCode`, `procedureCode`, `approvedAmountMinor` convertido a `PEN`, `currency`, `approvedAt`, `reviewId`, `revisionId`, `jobId`).
- **Selectores congelados:** Ver [SELECTORS.md](SELECTORS.md).

## Ejecución integrada con Docker Compose (sin modificar `compose.yaml`)

Desde la raíz del repositorio `docuflow-ai`:

```powershell
# Levantar plataforma completa + portal legacy en 127.0.0.1:8081
docker compose -f compose.yaml -f deploy/docker/compose.legacy-portal.example.yaml --profile full up --build -d

# Verificar salud del portal legacy
Invoke-RestMethod http://127.0.0.1:8081/health
```

- **URL local (loopback-only):** `http://127.0.0.1:8081`

## Pruebas automatizadas (`T-IMP-021`)

```powershell
python -m unittest discover -s legacy-portal/tests -v
```

Valida:
1. Salud del servicio (`GET /health`).
2. Registro real de expediente `DF-01` y obtención de `LEG-YYYY-NNNNNN`.
3. Registro real de expediente `DF-02`.
4. Prevención de duplicados por `expedientCode` con devolución del `externalCode` original y sin incrementar el total.
5. Búsqueda / conciliación (`FOUND` y `NOT_FOUND`) con recuperación exacta de `externalCode` y `confirmedAt`.
6. Persistencia efectiva tras reinicio del servidor sobre el mismo archivo SQLite.
7. Ausencia de API pública de sustitución (`404`).
