"""Tests for D06/A06 exact PEN monetary arithmetic and MONETARY_OVERFLOW guard."""

from decimal import Decimal

import pytest

from app.core.constants import (
    INT64_MAX,
    INT64_MIN,
    MONETARY_COLUMN_MINOR_MAX,
    MONETARY_COLUMN_MINOR_MIN,
)
from app.core.errors import MonetaryOverflowError, ValidationDomainError
from app.core.monetary import (
    check_minor_bounds,
    format_minor_units,
    multiply_exact,
    quantize_to_minor_units,
    sum_minor_units,
)


def test_d06_synthetic_line_item_example_and_round_half_up() -> None:
    # data-model.md example: 3.125 * 2.345678 = 7.33024375 -> S/ 7.33 -> 733 cents
    raw_product = multiply_exact("3.125", "2.345678")
    assert raw_product == Decimal("7.33024375")
    assert quantize_to_minor_units(raw_product) == 733
    assert format_minor_units(733) == "7.33"

    # Explicit discount S/ 0.13 -> net 7.20024375 -> S/ 7.20 -> 720 cents
    net_exact = raw_product - Decimal("0.13")
    assert net_exact == Decimal("7.20024375")
    assert quantize_to_minor_units(net_exact) == 720
    assert format_minor_units(720) == "7.20"

    # ROUND_HALF_UP boundary checks (NOT banker's rounding)
    assert quantize_to_minor_units("0.005") == 1
    assert quantize_to_minor_units("0.015") == 2
    assert quantize_to_minor_units("2.345") == 235
    assert quantize_to_minor_units("-0.005") == -1


def test_rejects_float_and_bool_monetary_inputs() -> None:
    with pytest.raises(ValidationDomainError):
        quantize_to_minor_units(7.33)  # type: ignore[arg-type]
    with pytest.raises(ValidationDomainError):
        quantize_to_minor_units(True)  # type: ignore[arg-type]
    with pytest.raises(ValidationDomainError):
        multiply_exact(3.125, "2.345678")  # type: ignore[arg-type]


def test_signed_64_bit_overflow_raises_monetary_overflow_422() -> None:
    assert check_minor_bounds(INT64_MAX, enforce_column_limit=False) == INT64_MAX
    assert check_minor_bounds(INT64_MIN, enforce_column_limit=False) == INT64_MIN

    with pytest.raises(MonetaryOverflowError) as exc_pos:
        check_minor_bounds(INT64_MAX + 1, enforce_column_limit=False, field="totalAmount")
    assert exc_pos.value.code == "MONETARY_OVERFLOW"
    assert exc_pos.value.status_code == 422

    with pytest.raises(MonetaryOverflowError) as exc_neg:
        check_minor_bounds(INT64_MIN - 1, enforce_column_limit=False, field="totalAmount")
    assert exc_neg.value.code == "MONETARY_OVERFLOW"
    assert exc_neg.value.status_code == 422

    with pytest.raises(MonetaryOverflowError):
        quantize_to_minor_units("92233720368547758.08", enforce_column_limit=False)

    with pytest.raises(MonetaryOverflowError):
        sum_minor_units([INT64_MAX, 1], enforce_column_limit=False)


def test_column_technical_limit_vs_int64_overflow() -> None:
    assert check_minor_bounds(MONETARY_COLUMN_MINOR_MAX) == MONETARY_COLUMN_MINOR_MAX
    assert check_minor_bounds(MONETARY_COLUMN_MINOR_MIN) == MONETARY_COLUMN_MINOR_MIN

    # Within int64 but beyond SQLite column limit -> INVALID_INPUT (422), not MONETARY_OVERFLOW
    with pytest.raises(ValidationDomainError) as exc:
        check_minor_bounds(MONETARY_COLUMN_MINOR_MAX + 1, enforce_column_limit=True)
    assert exc.value.code == "INVALID_INPUT"
    assert exc.value.status_code == 422
