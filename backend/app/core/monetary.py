"""Exact PEN monetary arithmetic and MONETARY_OVERFLOW guard (D06 / A06).

Rules enforced:
- Never accept or use Python `float`.
- Intermediate Decimal arithmetic with precision >= 50.
- Final quantization to 2 decimal places using ROUND_HALF_UP.
- Explicit check against signed 64-bit INTEGER bounds and SQLite column limits
  before converting to Python int for persistence.
- Overflow raises `MonetaryOverflowError` (error code `MONETARY_OVERFLOW`, HTTP 422).
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Context, Decimal, InvalidOperation, localcontext

from app.core.constants import (
    DECIMAL_INTERMEDIATE_PRECISION,
    INT64_MAX,
    INT64_MIN,
    MONETARY_COLUMN_MINOR_MAX,
    MONETARY_COLUMN_MINOR_MIN,
)
from app.core.errors import MonetaryOverflowError, ValidationDomainError

_QUANT_CENTS = Decimal("0.01")
_HUNDRED = Decimal("100")


def _decimal_context() -> Context:
    return Context(prec=DECIMAL_INTERMEDIATE_PRECISION, rounding=ROUND_HALF_UP)


def parse_exact_decimal(value: str | Decimal | int, *, field: str = "amount") -> Decimal:
    """Parse a canonical numeric string, Decimal, or int into Decimal; reject float."""
    if isinstance(value, bool) or isinstance(value, float):
        raise ValidationDomainError(
            message="Importe debe expresarse como cadena decimal exacta, no float.",
            field=field,
            field_code="INVALID_MONETARY_TYPE",
        )
    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValidationDomainError(
                message="Importe vacío no permitido.",
                field=field,
                field_code="EMPTY_MONETARY_VALUE",
            )
        try:
            dec = Decimal(stripped)
        except InvalidOperation as exc:
            raise ValidationDomainError(
                message="Formato decimal inválido.",
                field=field,
                field_code="INVALID_DECIMAL_FORMAT",
            ) from exc
    else:
        raise ValidationDomainError(
            message="Tipo no soportado para importe monetario.",
            field=field,
            field_code="INVALID_MONETARY_TYPE",
        )

    if not dec.is_finite():
        raise ValidationDomainError(
            message="Importe no finito no permitido.",
            field=field,
            field_code="NON_FINITE_DECIMAL",
        )
    return dec


def check_minor_bounds(
    minor_units: Decimal | int,
    *,
    enforce_column_limit: bool = True,
    field: str | None = None,
) -> int:
    """Validate signed 64-bit INTEGER bounds (and column limits) before int conversion."""
    if isinstance(minor_units, bool) or isinstance(minor_units, float):
        raise ValidationDomainError(
            message="Unidades menores deben ser enteras exactas.",
            field=field or "amount",
            field_code="INVALID_MINOR_TYPE",
        )

    with localcontext(_decimal_context()):
        dec_minor = Decimal(minor_units)
        if not dec_minor.is_finite():
            raise MonetaryOverflowError(field=field)

        if dec_minor != dec_minor.to_integral_value():
            raise ValidationDomainError(
                message="Las unidades menores deben ser enteras exactas tras el redondeo.",
                field=field or "amount",
                field_code="NON_INTEGRAL_MINOR_UNITS",
            )

        if dec_minor < Decimal(INT64_MIN) or dec_minor > Decimal(INT64_MAX):
            raise MonetaryOverflowError(field=field)

        as_int = int(dec_minor)
        if enforce_column_limit and (
            as_int < MONETARY_COLUMN_MINOR_MIN or as_int > MONETARY_COLUMN_MINOR_MAX
        ):
            raise ValidationDomainError(
                message="Importe supera el límite técnico de la columna monetaria.",
                field=field or "amount",
                field_code="MONETARY_COLUMN_LIMIT_EXCEEDED",
            )
        return as_int


def quantize_to_minor_units(
    value: str | Decimal | int,
    *,
    enforce_column_limit: bool = True,
    field: str | None = None,
) -> int:
    """Quantize a PEN Decimal value with ROUND_HALF_UP and return verified integer cents."""
    dec = parse_exact_decimal(value, field=field or "amount")
    with localcontext(_decimal_context()):
        quantized = dec.quantize(_QUANT_CENTS, rounding=ROUND_HALF_UP)
        minor_dec = (quantized * _HUNDRED).to_integral_exact(rounding=ROUND_HALF_UP)
    return check_minor_bounds(
        minor_dec,
        enforce_column_limit=enforce_column_limit,
        field=field,
    )


def multiply_exact(
    quantity: str | Decimal | int,
    unit_price: str | Decimal | int,
) -> Decimal:
    """Multiply quantity * unit_price with precision >= 50 without premature rounding."""
    q = parse_exact_decimal(quantity, field="quantity")
    p = parse_exact_decimal(unit_price, field="unitPrice")
    with localcontext(_decimal_context()):
        return q * p


def sum_minor_units(
    values: Iterable[int],
    *,
    enforce_column_limit: bool = True,
    field: str | None = None,
) -> int:
    """Sum integer minor units in Decimal (never SQLite SUM) with overflow guard."""
    with localcontext(_decimal_context()):
        total = Decimal(0)
        for item in values:
            if isinstance(item, bool) or not isinstance(item, int):
                raise ValidationDomainError(
                    message="Todos los sumandos monetarios deben ser enteros exactos.",
                    field=field or "amount",
                    field_code="INVALID_MINOR_TYPE",
                )
            total += Decimal(item)
            if total < Decimal(INT64_MIN) or total > Decimal(INT64_MAX):
                raise MonetaryOverflowError(field=field)
    return check_minor_bounds(
        total,
        enforce_column_limit=enforce_column_limit,
        field=field,
    )


def format_minor_units(minor_units: int) -> str:
    """Format verified integer cents into canonical PEN decimal string (e.g. 733 -> '7.33')."""
    checked = check_minor_bounds(minor_units, enforce_column_limit=False)
    sign = "-" if checked < 0 else ""
    abs_val = abs(checked)
    major, minor = divmod(abs_val, 100)
    return f"{sign}{major}.{minor:02d}"
