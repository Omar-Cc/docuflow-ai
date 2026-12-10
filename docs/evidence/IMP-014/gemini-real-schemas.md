# IMP-014 — Evidencia real de Google Gemini (`gemini-3.1-flash-lite`) en los 6 esquemas congelados

**Fecha:** 2026-12-09 (America/Lima) · **Entorno:** `DEV` (`AGY-01`)  
**Modelo:** `gemini-3.1-flash-lite` · **Thinking level:** `MINIMAL` · **SDK:** `google-genai 3.9.0` (sin fallback, `attempts=1`)  
**Estado:** `PASS` (`real`, 10/10 llamadas reales sobre 5 documentos sintéticos: 5 clasificaciones Zero-shot + 5 extracciones Few-shot, incluyendo PDF digital y PNG multimodal, validados estrictamente contra los 6 contratos Draft 2020-12 en Pydantic v2).

## Resultados por esquema congelado

| Esquema / Slot | Medio / Modo | Prompt Version | Clasificación (`real`) | Latencia cls / ext (ms) | Tokens totales cls / ext | Validación Pydantic estricta |
|---|---|---|---|---:|---:|---|
| `classification-result` + `DOC-R01` | `application/pdf` (`DIGITAL_TEXT`) | `document-classifier.v1` → `reimbursement-request-extractor.v1` | `DOC-R01` (`CLASSIFIED`) | `4,489` / `2,311` | `488` / `1,146` | `PASS` |
| `classification-result` + `DOC-R02` | `image/png` (`MULTIMODAL_BYTES`) | `document-classifier.v1` → `expense-extractor.v1` | `DOC-R02` (`CLASSIFIED`) | `2,313` / `3,107` | `1,430` / `2,416` | `PASS` (preserva ceros `000045` y RUC `20123456789`) |
| `classification-result` + `DOC-R03` | `application/pdf` (`DIGITAL_TEXT`) | `document-classifier.v1` → `payment-extractor.v1` | `DOC-R03` (`CLASSIFIED`) | `1,215` / `1,831` | `496` / `924` | `PASS` |
| `classification-result` + `DOC-C01` | `application/pdf` (`DIGITAL_TEXT`) | `document-classifier.v1` → `purchase-extractor.v1` | `DOC-C01` (`CLASSIFIED`) | `2,013` / `2,851` | `543` / `1,166` | `PASS` |
| `classification-result` + `DOC-C02` | `application/pdf` (`DIGITAL_TEXT`) | `document-classifier.v1` → `quotation-extractor.v1` | `DOC-C02` (`CLASSIFIED`) | `11,116` / `2,917` | `648` / `1,615` | `PASS` (`5` campos `NOT_APPLICABLE` en `unknownFields`, `null` preservado) |

## Garantías verificadas

- **Sin secretos expuestos:** `GEMINI_API_KEY` consumida únicamente en memoria desde configuración privada; nunca impresa ni registrada en logs ni versionada en Git.
- **Sin datos personales reales:** 100 % documentos sintéticos generados con PyMuPDF y Pillow.
- **Validación local autoritativa (`RN-007`):** proyección Structured Outputs compatible con `google-genai` validada posteriormente con Pydantic v2 `extra="forbid", strict=True`, validación de punteros RFC 6901, límites de página y consistencia `unknownFields`/`null`.
