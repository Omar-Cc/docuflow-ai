"""Deterministic business rules engine for DF-02 Adquisiciones (RN-C01 .. RN-C07, IMP-016).

Strictly implements docs/domain/business-rules.md and ADR D06 / A06:
- RN-C01: Completitud documental (DOC-C01, DOC-C02).
- RN-C02: Vigencia de cotización en America/Lima (reference_date <= validUntil;
  conflicto con validFrom remite a revisión funcional -> PENDING).
- RN-C03: Concordancia de partidas (SKU fiable en ambos o nombre+unidad normalizados;
  consolidación de repetidas inequívocas; cantidades exactas; ambigüedad -> PENDING).
- RN-C04: Límite presupuestario estricto (totalAmount <= budgetAmount en PEN, SIN tolerancia).
- RN-C05: Positividad estricta (> 0, sin tolerancia) de cantidades, precios unitarios y totales.
- RN-C06: Aritmética Decimal de cotización (prec>=50, ROUND_HALF_UP, |diff| <= 1 céntimo,
  guarda MONETARY_OVERFLOW, impuestos/descuentos explícitos sin inferir ajustes fiscales).
- RN-C07: Identidad del proveedor, RUC (11 dígitos) y datos documentales en DOC-C02.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from app.core.constants import (
    CURRENCY_PEN,
    MONETARY_TOLERANCE_MINOR,
    DocumentType,
    ValidationOutcome,
    ValidationSeverity,
)
from app.core.monetary import (
    check_minor_bounds,
    format_minor_units,
    multiply_exact,
    parse_exact_decimal,
    quantize_to_minor_units,
    sum_minor_units,
)
from app.db.models import Document
from app.modules.validation.rules_df01 import RUC_FORMAT_PATTERN, EvaluatedFinding

_DF02_REQUIRED_SLOTS: tuple[DocumentType, ...] = (
    DocumentType.DOC_C01,
    DocumentType.DOC_C02,
)


@dataclass(frozen=True)
class Df02EvaluationOutput:
    """All DF-02 findings plus exact minor-unit summary columns for `validation_runs`."""

    findings: list[EvaluatedFinding]
    requested_amount_minor: int | None  # budgetAmount
    document_total_minor: int | None  # quotation totalAmount
    paid_amount_minor: int | None  # always None for DF-02


def _norm_key(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip()).casefold()
    return cleaned if cleaned else None


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _try_quantize(raw: Any, *, field: str) -> int | None:
    if raw is None:
        return None
    return quantize_to_minor_units(raw, field=field)


def _evaluate_rn_c03_items(
    c01: dict[str, Any] | None,
    c02: dict[str, Any] | None,
) -> EvaluatedFinding:
    """Compare requested items (DOC-C01) vs quoted items (DOC-C02) per D06."""
    c01_items = c01.get("items") if isinstance(c01, dict) else None
    c02_items = c02.get("items") if isinstance(c02, dict) else None
    if (
        not isinstance(c01_items, list)
        or not c01_items
        or not isinstance(c02_items, list)
        or not c02_items
    ):
        return EvaluatedFinding(
            rule_id="RN-C03",
            subject_key="DOC-C01/DOC-C02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.BLOCK,
            message="Partidas incompletas o ausentes en DOC-C01 o DOC-C02.",
            evidence={
                "c01ItemCount": len(c01_items) if isinstance(c01_items, list) else 0,
                "c02ItemCount": len(c02_items) if isinstance(c02_items, list) else 0,
            },
        )

    c01_skus = {_norm_key(it.get("sku")) for it in c01_items if _norm_key(it.get("sku"))}
    c02_skus = {_norm_key(it.get("sku")) for it in c02_items if _norm_key(it.get("sku"))}
    shared_skus = c01_skus & c02_skus

    def _consolidate(
        items: list[dict[str, Any]],
        *,
        source: str,
    ) -> tuple[dict[tuple[str, str, str], Decimal], list[str], dict[str, set[str]]]:
        consolidated: dict[tuple[str, str, str], Decimal] = {}
        ambiguous: list[str] = []
        sku_units: dict[str, set[str]] = {}
        for idx, item in enumerate(items):
            sku = _norm_key(item.get("sku"))
            name = _norm_key(item.get("name"))
            unit = _norm_key(item.get("unit"))
            qty_raw = item.get("quantity")
            if qty_raw is None or unit is None:
                ambiguous.append(f"{source}[{idx}]: falta unidad o cantidad")
                continue
            qty = parse_exact_decimal(qty_raw, field=f"{source}.items.{idx}.quantity")

            if sku and sku in shared_skus:
                key = ("SKU", sku, unit)
                sku_units.setdefault(sku, set()).add(unit)
            elif name:
                key = ("NAME", name, unit)
            else:
                ambiguous.append(f"{source}[{idx}]: falta SKU fiable y nombre de ítem")
                continue

            consolidated[key] = consolidated.get(key, Decimal(0)) + qty
        return consolidated, ambiguous, sku_units

    req_map, req_amb, req_sku_units = _consolidate(c01_items, source="DOC-C01")
    quo_map, quo_amb, quo_sku_units = _consolidate(c02_items, source="DOC-C02")

    # Detect SKU matched across both documents but with differing units (no automatic conversion!)
    unit_conflicts: list[str] = []
    for sku in shared_skus:
        r_units = req_sku_units.get(sku, set())
        q_units = quo_sku_units.get(sku, set())
        if r_units != q_units:
            unit_conflicts.append(
                f"SKU '{sku}' con unidades distintas ({sorted(r_units)} vs {sorted(q_units)})"
            )

    if req_amb or quo_amb or unit_conflicts:
        reasons = req_amb + quo_amb + unit_conflicts
        return EvaluatedFinding(
            rule_id="RN-C03",
            subject_key="DOC-C01/DOC-C02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.BLOCK,
            message=(
                "Concordancia de partidas requiere revisión humana: " + "; ".join(reasons[:5])
            ),
            evidence={"ambiguities": reasons},
        )

    mismatches: list[str] = []
    for key, req_qty in req_map.items():
        if key not in quo_map:
            mismatches.append(f"Partida solicitada ausente en cotización: {key[1]} ({key[2]})")
        elif quo_map[key] != req_qty:
            mismatches.append(
                f"Cantidad distinta para {key[1]} ({key[2]}): "
                f"solicitado={req_qty} vs cotizado={quo_map[key]}"
            )
    for key in quo_map:
        if key not in req_map:
            mismatches.append(f"Partida adicional no solicitada en cotización: {key[1]} ({key[2]})")

    if mismatches:
        return EvaluatedFinding(
            rule_id="RN-C03",
            subject_key="DOC-C01/DOC-C02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.BLOCK,
            message="Incongruencia de partidas entre solicitud y cotización: "
            + "; ".join(mismatches[:5]),
            evidence={"mismatches": mismatches},
        )

    return EvaluatedFinding(
        rule_id="RN-C03",
        subject_key="DOC-C01/DOC-C02",
        outcome=ValidationOutcome.PASS,
        severity=ValidationSeverity.BLOCK,
        message=(
            f"Las {len(req_map)} partidas consolidadas coinciden exactamente "
            "en identidad, unidad y cantidad."
        ),
        evidence={"matchedCount": len(req_map)},
    )


def _evaluate_rn_c06_arithmetic(c02: dict[str, Any] | None) -> EvaluatedFinding:
    """Verify quotation Decimal arithmetic with ROUND_HALF_UP and <= 1 cent tolerance."""
    if c02 is None:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.BLOCK,
            message="Cotización DOC-C02 ausente para verificación aritmética.",
            evidence={"reason": "DOC_C02_ABSENT"},
        )

    items = c02.get("items")
    declared_total_raw = c02.get("totalAmount")
    currency = c02.get("currency")
    if currency is not None and currency != CURRENCY_PEN:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.BLOCK,
            message=f"Moneda no conforme en DOC-C02: se exige PEN (observado {currency}).",
            evidence={"currency": currency, "expected": CURRENCY_PEN},
        )
    if not isinstance(items, list) or not items or declared_total_raw is None:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.BLOCK,
            message="Faltan partidas o total general en DOC-C02 para verificar aritmética.",
            evidence={"hasItems": bool(items), "hasTotal": declared_total_raw is not None},
        )

    line_totals_for_sum: list[int] = []
    line_errors: list[str] = []
    line_pending: list[str] = []

    for idx, item in enumerate(items):
        qty_raw = item.get("quantity")
        unit_price_raw = item.get("unitPrice")
        if qty_raw is None or unit_price_raw is None:
            line_pending.append(f"items[{idx}]: falta quantity o unitPrice")
            continue

        raw_product = multiply_exact(qty_raw, unit_price_raw)
        calc_line_sub_minor = quantize_to_minor_units(
            raw_product,
            field=f"items.{idx}.lineSubtotal",
        )

        decl_line_sub = _try_quantize(
            item.get("lineSubtotal"),
            field=f"items.{idx}.lineSubtotal",
        )
        if (
            decl_line_sub is not None
            and abs(calc_line_sub_minor - decl_line_sub) > MONETARY_TOLERANCE_MINOR
        ):
            line_errors.append(
                f"items[{idx}] subtotal calculado {format_minor_units(calc_line_sub_minor)} "
                f"vs declarado {format_minor_units(decl_line_sub)}"
            )

        line_disc = (
            _try_quantize(item.get("discountAmount"), field=f"items.{idx}.discountAmount") or 0
        )
        line_tax = _try_quantize(item.get("taxAmount"), field=f"items.{idx}.taxAmount") or 0
        price_basis = item.get("priceBasis")
        has_line_adj = (line_disc != 0) or (line_tax != 0)

        if has_line_adj and price_basis is None:
            line_pending.append(f"items[{idx}]: ajustes presentes sin priceBasis claro")
            continue

        if price_basis == "BEFORE_ADJUSTMENTS":
            expected_line_total = check_minor_bounds(
                calc_line_sub_minor - line_disc + line_tax,
                field=f"items.{idx}.lineTotal",
            )
        else:
            # FINAL (or no adjustments)
            expected_line_total = calc_line_sub_minor

        decl_line_total = _try_quantize(item.get("lineTotal"), field=f"items.{idx}.lineTotal")
        if (
            decl_line_total is not None
            and abs(expected_line_total - decl_line_total) > MONETARY_TOLERANCE_MINOR
        ):
            line_errors.append(
                f"items[{idx}] total línea calculado {format_minor_units(expected_line_total)} "
                f"vs declarado {format_minor_units(decl_line_total)}"
            )

        line_totals_for_sum.append(expected_line_total)

    if line_errors:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.BLOCK,
            message="Inconsistencia aritmética en partidas de DOC-C02: "
            + "; ".join(line_errors[:4]),
            evidence={"lineErrors": line_errors},
        )
    if line_pending:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.PENDING,
            severity=ValidationSeverity.BLOCK,
            message="Desglose aritmético de partidas pendiente de revisión: "
            + "; ".join(line_pending[:4]),
            evidence={"linePending": line_pending},
        )

    calc_subtotal_minor = sum_minor_units(line_totals_for_sum, field="subtotal")
    decl_subtotal_minor = _try_quantize(c02.get("subtotal"), field="subtotal")
    if (
        decl_subtotal_minor is not None
        and abs(calc_subtotal_minor - decl_subtotal_minor) > MONETARY_TOLERANCE_MINOR
    ):
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.FAIL,
            severity=ValidationSeverity.BLOCK,
            message=(
                f"Subtotal general inconsistente: calculado "
                f"{format_minor_units(calc_subtotal_minor)} "
                f"vs declarado {format_minor_units(decl_subtotal_minor)} PEN."
            ),
            evidence={
                "calculatedSubtotalMinor": calc_subtotal_minor,
                "declaredSubtotalMinor": decl_subtotal_minor,
            },
        )

    header_disc = _try_quantize(c02.get("discountAmount"), field="discountAmount") or 0
    header_tax = _try_quantize(c02.get("taxAmount"), field="taxAmount") or 0
    calc_total_minor = check_minor_bounds(
        calc_subtotal_minor - header_disc + header_tax,
        field="totalAmount",
    )
    decl_total_minor = quantize_to_minor_units(declared_total_raw, field="totalAmount")
    diff_total = abs(calc_total_minor - decl_total_minor)

    if diff_total <= MONETARY_TOLERANCE_MINOR:
        return EvaluatedFinding(
            rule_id="RN-C06",
            subject_key="DOC-C02",
            outcome=ValidationOutcome.PASS,
            severity=ValidationSeverity.BLOCK,
            message=(
                f"Aritmética de cotización conforme: calculado "
                f"{format_minor_units(calc_total_minor)} "
                f"vs declarado {format_minor_units(decl_total_minor)} PEN "
                f"(diff={diff_total} cént.)."
            ),
            evidence={
                "calculatedSubtotalMinor": calc_subtotal_minor,
                "headerDiscountMinor": header_disc,
                "headerTaxMinor": header_tax,
                "calculatedTotalMinor": calc_total_minor,
                "declaredTotalMinor": decl_total_minor,
                "diffMinor": diff_total,
            },
        )

    return EvaluatedFinding(
        rule_id="RN-C06",
        subject_key="DOC-C02",
        outcome=ValidationOutcome.FAIL,
        severity=ValidationSeverity.BLOCK,
        message=(
            f"Total general inconsistente en DOC-C02: calculado "
            f"{format_minor_units(calc_total_minor)} "
            f"vs declarado {format_minor_units(decl_total_minor)} PEN "
            f"(diferencia {format_minor_units(diff_total)} PEN > S/ 0.01)."
        ),
        evidence={
            "calculatedSubtotalMinor": calc_subtotal_minor,
            "headerDiscountMinor": header_disc,
            "headerTaxMinor": header_tax,
            "calculatedTotalMinor": calc_total_minor,
            "declaredTotalMinor": decl_total_minor,
            "diffMinor": diff_total,
        },
    )


def evaluate_df02_rules(
    *,
    reference_local_date: date,
    revision_documents: dict[DocumentType, Document],
    effective_by_type: dict[DocumentType, dict[str, Any]],
) -> Df02EvaluationOutput:
    """Evaluate all 7 deterministic DF-02 rules (RN-C01 .. RN-C07)."""
    findings: list[EvaluatedFinding] = []
    c01 = effective_by_type.get(DocumentType.DOC_C01)
    c02 = effective_by_type.get(DocumentType.DOC_C02)

    # RN-C01: Completitud documental
    missing_slots = [dt.value for dt in _DF02_REQUIRED_SLOTS if dt not in revision_documents]
    unextracted_slots = [
        dt.value
        for dt in _DF02_REQUIRED_SLOTS
        if dt in revision_documents and dt not in effective_by_type
    ]
    if not missing_slots and not unextracted_slots:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C01",
                subject_key="DF-02",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Los 2 documentos obligatorios de DF-02 (DOC-C01, DOC-C02) están presentes."
                ),
                evidence={"present": [dt.value for dt in _DF02_REQUIRED_SLOTS], "missing": []},
            )
        )
    else:
        details = []
        if missing_slots:
            details.append(f"faltantes: {', '.join(missing_slots)}")
        if unextracted_slots:
            details.append(f"sin extracción válida: {', '.join(unextracted_slots)}")
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C01",
                subject_key="DF-02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=f"Completitud documental DF-02 pendiente ({'; '.join(details)}).",
                evidence={"missing": missing_slots, "unextracted": unextracted_slots},
            )
        )

    # RN-C02: Vigencia de cotización en America/Lima
    valid_until = _parse_iso_date(c02.get("validUntil") if c02 else None)
    valid_from = _parse_iso_date(c02.get("validFrom") if c02 else None)
    if c02 is None or valid_until is None:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C02",
                subject_key="DOC-C02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="Fecha de vencimiento de cotización (validUntil) ausente o ilegible.",
                evidence={
                    "referenceLocalDate": reference_local_date.isoformat(),
                    "validUntil": None,
                },
            )
        )
    elif reference_local_date > valid_until:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C02",
                subject_key="DOC-C02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Cotización vencida: vencimiento {valid_until.isoformat()} anterior a fecha "
                    f"de evaluación {reference_local_date.isoformat()} (America/Lima)."
                ),
                evidence={
                    "referenceLocalDate": reference_local_date.isoformat(),
                    "validUntil": valid_until.isoformat(),
                    "validFrom": valid_from.isoformat() if valid_from else None,
                },
            )
        )
    elif valid_from is not None and (reference_local_date < valid_from or valid_from > valid_until):
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C02",
                subject_key="DOC-C02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Conflicto con inicio de vigencia explícito "
                    f"(validFrom={valid_from.isoformat()}) en fecha "
                    f"{reference_local_date.isoformat()} (America/Lima); remitido a revisión."
                ),
                evidence={
                    "referenceLocalDate": reference_local_date.isoformat(),
                    "validFrom": valid_from.isoformat(),
                    "validUntil": valid_until.isoformat(),
                },
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C02",
                subject_key="DOC-C02",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Cotización vigente hasta {valid_until.isoformat()} "
                    f"(evaluado el {reference_local_date.isoformat()} America/Lima)."
                ),
                evidence={
                    "referenceLocalDate": reference_local_date.isoformat(),
                    "validUntil": valid_until.isoformat(),
                    "validFrom": valid_from.isoformat() if valid_from else None,
                },
            )
        )

    # RN-C03: Concordancia de partidas
    findings.append(_evaluate_rn_c03_items(c01, c02))

    # Quantize budget & quotation total
    budget_minor = _try_quantize(c01.get("budgetAmount") if c01 else None, field="budgetAmount")
    total_minor = _try_quantize(c02.get("totalAmount") if c02 else None, field="totalAmount")
    c01_curr = c01.get("currency") if c01 else None
    c02_curr = c02.get("currency") if c02 else None

    # RN-C04: Límite presupuestario (strict <=, NO tolerance)
    if budget_minor is None or total_minor is None or c01_curr is None or c02_curr is None:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C04",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="Falta presupuesto, total cotizado o moneda para validar RN-C04.",
                evidence={
                    "budgetAmountMinor": budget_minor,
                    "totalAmountMinor": total_minor,
                    "currencies": [c01_curr, c02_curr],
                },
            )
        )
    elif c01_curr != CURRENCY_PEN or c02_curr != CURRENCY_PEN:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C04",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Moneda no conforme en RN-C04: se exige PEN "
                    f"(DOC-C01={c01_curr}, DOC-C02={c02_curr})."
                ),
                evidence={"c01Currency": c01_curr, "c02Currency": c02_curr, "expected": "PEN"},
            )
        )
    elif total_minor <= budget_minor:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C04",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Total cotizado ({format_minor_units(total_minor)} PEN) dentro del "
                    f"presupuesto ({format_minor_units(budget_minor)} PEN)."
                ),
                evidence={
                    "budgetAmountMinor": budget_minor,
                    "totalAmountMinor": total_minor,
                    "diffMinor": budget_minor - total_minor,
                },
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C04",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    f"Total cotizado ({format_minor_units(total_minor)} PEN) supera el presupuesto "
                    f"({format_minor_units(budget_minor)} PEN) sin tolerancia."
                ),
                evidence={
                    "budgetAmountMinor": budget_minor,
                    "totalAmountMinor": total_minor,
                    "excessMinor": total_minor - budget_minor,
                },
            )
        )

    # RN-C05: Positividad estricta (> 0, sin tolerancia)
    non_positive_fields: list[str] = []
    missing_numeric: list[str] = []
    if budget_minor is None:
        missing_numeric.append("DOC-C01.budgetAmount")
    elif budget_minor <= 0:
        non_positive_fields.append(f"DOC-C01.budgetAmount={format_minor_units(budget_minor)}")

    if total_minor is None:
        missing_numeric.append("DOC-C02.totalAmount")
    elif total_minor <= 0:
        non_positive_fields.append(f"DOC-C02.totalAmount={format_minor_units(total_minor)}")

    c01_items = c01.get("items") if isinstance(c01, dict) else None
    if not isinstance(c01_items, list) or not c01_items:
        missing_numeric.append("DOC-C01.items")
    else:
        for idx, it in enumerate(c01_items):
            q_raw = it.get("quantity")
            if q_raw is None:
                missing_numeric.append(f"DOC-C01.items[{idx}].quantity")
            elif parse_exact_decimal(q_raw, field=f"DOC-C01.items.{idx}.quantity") <= Decimal(0):
                non_positive_fields.append(f"DOC-C01.items[{idx}].quantity={q_raw}")

    c02_items = c02.get("items") if isinstance(c02, dict) else None
    if not isinstance(c02_items, list) or not c02_items:
        missing_numeric.append("DOC-C02.items")
    else:
        for idx, it in enumerate(c02_items):
            q_raw = it.get("quantity")
            p_raw = it.get("unitPrice")
            if q_raw is None:
                missing_numeric.append(f"DOC-C02.items[{idx}].quantity")
            elif parse_exact_decimal(q_raw, field=f"DOC-C02.items.{idx}.quantity") <= Decimal(0):
                non_positive_fields.append(f"DOC-C02.items[{idx}].quantity={q_raw}")
            if p_raw is None:
                missing_numeric.append(f"DOC-C02.items[{idx}].unitPrice")
            elif parse_exact_decimal(p_raw, field=f"DOC-C02.items.{idx}.unitPrice") <= Decimal(0):
                non_positive_fields.append(f"DOC-C02.items[{idx}].unitPrice={p_raw}")

    if non_positive_fields:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C05",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.FAIL,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Cantidades, precios unitarios e importes deben ser estrictamente > 0: "
                    + ", ".join(non_positive_fields[:5])
                ),
                evidence={"nonPositive": non_positive_fields},
            )
        )
    elif missing_numeric:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C05",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message="Valores numéricos pendientes para RN-C05: "
                + ", ".join(missing_numeric[:5]),
                evidence={"missing": missing_numeric},
            )
        )
    else:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C05",
                subject_key="DOC-C01/DOC-C02",
                outcome=ValidationOutcome.PASS,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Todas las cantidades, precios unitarios y totales son estrictamente positivos."
                ),
                evidence={"checked": True},
            )
        )

    # RN-C06: Aritmética de cotización
    findings.append(_evaluate_rn_c06_arithmetic(c02))

    # RN-C07: Identidad del proveedor, RUC y datos documentales
    supplier = c02.get("supplier") if c02 else None
    supplier_ruc = c02.get("supplierRuc") if c02 else None
    issue_date = c02.get("issueDate") if c02 else None
    missing_sup: list[str] = []
    if not isinstance(supplier, str) or not supplier.strip():
        missing_sup.append("supplier")
    if not isinstance(supplier_ruc, str) or not supplier_ruc.strip():
        missing_sup.append("supplierRuc")
    if not isinstance(issue_date, str) or not issue_date.strip():
        missing_sup.append("issueDate")

    if c02 is None or missing_sup:
        findings.append(
            EvaluatedFinding(
                rule_id="RN-C07",
                subject_key="DOC-C02",
                outcome=ValidationOutcome.PENDING,
                severity=ValidationSeverity.BLOCK,
                message=(
                    "Identidad o datos documentales del proveedor pendientes en DOC-C02 "
                    f"({', '.join(missing_sup) if missing_sup else 'DOC-C02'})."
                ),
                evidence={"missingFields": missing_sup},
            )
        )
    else:
        normalized_ruc = supplier_ruc.strip()
        if not RUC_FORMAT_PATTERN.fullmatch(normalized_ruc):
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-C07",
                    subject_key="DOC-C02",
                    outcome=ValidationOutcome.FAIL,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        f"RUC de proveedor inválido en DOC-C02: debe tener exactamente 11 dígitos "
                        f"(observado longitud {len(normalized_ruc)})."
                    ),
                    evidence={"rucLength": len(normalized_ruc), "validFormat": False},
                )
            )
        else:
            findings.append(
                EvaluatedFinding(
                    rule_id="RN-C07",
                    subject_key="DOC-C02",
                    outcome=ValidationOutcome.PASS,
                    severity=ValidationSeverity.BLOCK,
                    message=(
                        "Proveedor identificado con RUC válido (11 dígitos) y fecha de emisión."
                    ),
                    evidence={"supplierPresent": True, "rucValid": True, "issueDatePresent": True},
                )
            )

    return Df02EvaluationOutput(
        findings=findings,
        requested_amount_minor=budget_minor,
        document_total_minor=total_minor,
        paid_amount_minor=None,
    )
