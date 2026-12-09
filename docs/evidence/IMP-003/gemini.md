# PF-21 — Evidencia real de Google Gemini API (`gemini-3.1-flash-lite`)

**Fecha de verificación real:** 2026-12-09 (UTC / America/Lima) · **Entorno:** `DEV` (Antigravity CLI + entorno virtual temporal aislado)  
**Estado:** `PASS` (2 de 2 generaciones sintéticas autorizadas completadas sin fallback ni reintentos automáticos; cuota exacta del proyecto sujeta a monitoreo en AI Studio).

## 1. Configuración y disponibilidad del modelo

| Comprobación | Resultado observado |
|---|---|
| Variables `.env` | `GEMINI_API_KEY` SET (sin revelar valor), `GEMINI_MODEL=gemini-3.1-flash-lite` |
| Conectividad TLS | `generativelanguage.googleapis.com:443` → `TLSv1.3` OK (101 ms) |
| Metadatos (`GET /v1beta/models/gemini-3.1-flash-lite`) | `HTTP 200` (405 ms) · `model_reported=models/gemini-3.1-flash-lite` · `version=3.1-flash-lite-05-2026` · `displayName=Gemini 3.1 Flash Lite` |
| Capacidades reportadas | `generateContent` soportado (`true`), `thinking=true`, `inputTokenLimit=1,048,576`, `outputTokenLimit=65,536` |
| Condiciones económicas | Google AI Studio ofrece capa gratuita (Free Tier) para `gemini-3.1-flash-lite` bajo límites de desarrollador; no se activó facturación. *(La API de metadatos no devuelve el saldo/tier de la cuenta; el responsable mantiene control en el panel de AI Studio).* |
| Fixtures locales Pydantic | `PASS_LOCAL_FIXTURES_ONLY`: PDF sintético (1,430 bytes) y PNG sintético (6,683 bytes) validados localmente con `unknown_field=null` y rechazo de campo faltante. |

## 2. Resultados de las 2 generaciones sintéticas autorizadas

Ejecutadas mediante `smoke-providers.py gemini --confirm-no-additional-charge` con `thinkingConfig.thinkingLevel = "MINIMAL"`, `responseMimeType = "application/json"`, `responseJsonSchema` estricto y validación Pydantic v2 (`extra="forbid", strict=True`):

| Caso | Timestamp UTC | Modelo efectivo | Thinking level | HTTP | Latencia | Tokens (in / out / thoughts / total) | Resultado estructurado validado | Validación Pydantic y `null` | Archivo marcador |
|---|---|---|---|---:|---:|---|---|---|---|
| **PDF sintético** (1,430 B) | `2026-12-09T18:36:22+00:00` | `gemini-3.1-flash-lite` | `MINIMAL` | `200` | `2,033 ms` | `556` / `38` / `0` *(no emitido)* / `594` | `{"reference": "DOCUFLOW-PDF-LOCAL", "amount": "123.45", "unknown_field": null}` | `PASS_SYNTHETIC` (`unknown_field_is_null=true`) | [attempt-gemini-pdf.json](attempt-gemini-pdf.json) |
| **PNG sintético** (6,683 B) | `2026-12-09T18:36:27+00:00` | `gemini-3.1-flash-lite` | `MINIMAL` | `200` | `4,909 ms` | `1,100` / `29` / `0` *(no emitido)* / `1,129` | `{"reference": "DOCUFLOW-IMAGE-LOCAL", "amount": "67.89", "unknown_field": null}` | `PASS_SYNTHETIC` (`unknown_field_is_null=true`) | [attempt-gemini-png.json](attempt-gemini-png.json) |

## 3. Observaciones técnicas

- **Presupuesto cumplido:** exactamente **2 de 2** solicitudes autorizadas ejecutadas, con marcadores persistentes (`attempt-gemini-pdf.json` y `attempt-gemini-png.json`) que impiden repeticiones accidentales. Sin reintentos automáticos ni fallback de modelo.
- **Razonamiento minimal:** `totalTokenCount == promptTokenCount + candidatesTokenCount` en ambos casos (cero sobrecosto de tokens de pensamiento), con latencias de **2.03 s** (PDF) y **4.91 s** (PNG), muy por debajo del objetivo inicial RNF-002 (< 15 s mediana).
- **Alcance de la prueba:** acredita conectividad autenticada, procesamiento multimodal PDF/PNG, `thinkingLevel=MINIMAL`, Structured Outputs y preservación de `null` en un esquema sintético mínimo. La validación con los esquemas completos de DOC-R01..R03 y DOC-C01..C02 corresponde a IMP-014.

[Índice IMP-003](README.md) · [Matriz PF-01 a PF-26](matriz-preflight.md)
