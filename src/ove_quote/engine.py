"""Pure deterministic auto-parts quoting calculation engine."""

from __future__ import annotations

import re
from decimal import (
    ROUND_CEILING,
    ROUND_HALF_UP,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)

from ove_quote.models import CustomerTier, QuoteBreakdown, QuoteLineInput, QuoteRequest

TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_UNIT_PRICE = Decimal("1000000.00")
MAX_CORE_DEPOSIT = Decimal("100000.00")
MAX_PROMO_AMOUNT = Decimal("1000000.00")
MAX_TAX_RATE = Decimal("0.25")
MAX_COMBINED_DISCOUNT_RATE = Decimal("0.22")
GROSS_MARGIN_FLOOR_RATIO = Decimal("0.50")
FREE_SHIPPING_THRESHOLD = Decimal("500.00")
BASE_SHIPPING_FEE = Decimal("25.00")
URGENT_SURCHARGE_FEE = Decimal("40.00")


def _make_quote_context() -> Context:
    """Create a fully explicit Decimal context independent of decimal.DefaultContext."""
    return Context(
        prec=28,
        rounding=ROUND_HALF_UP,
        Emin=-999999,
        Emax=999999,
        capitals=1,
        clamp=0,
        flags=[],
        traps=[InvalidOperation, DivisionByZero, Overflow],
    )


QUOTE_DECIMAL_CONTEXT = _make_quote_context()

SKU_PATTERN = re.compile(r"^[A-Z0-9_-]{1,64}$")

TIER_RATES: dict[CustomerTier, Decimal] = {
    CustomerTier.RETAIL: Decimal("0.00"),
    CustomerTier.WORKSHOP: Decimal("0.08"),
    CustomerTier.DISTRIBUTOR: Decimal("0.15"),
}


def _require_decimal(value: object, field_name: str, *, min_exponent: int = -2) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal instance")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite Decimal")
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int) or exponent < min_exponent:
        raise ValueError(f"{field_name} exceeds maximum decimal precision ({-min_exponent} places)")
    return value


def _quantize_money(amount: Decimal) -> Decimal:
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _resolve_volume_rate(total_quantity: int) -> Decimal:
    if total_quantity >= 100:
        return Decimal("0.10")
    if total_quantity >= 50:
        return Decimal("0.06")
    if total_quantity >= 10:
        return Decimal("0.03")
    return ZERO


def _validate_line(line: QuoteLineInput, seen_skus: set[str]) -> tuple[Decimal, Decimal]:
    if not isinstance(line, QuoteLineInput):
        raise TypeError("Each item in request.lines must be a QuoteLineInput")
    if not isinstance(line.sku, str):
        raise TypeError("sku must be a string")

    normalized_sku = line.sku.strip().upper()
    if not SKU_PATTERN.match(normalized_sku):
        raise ValueError(f"Invalid SKU format: {line.sku!r}")
    if normalized_sku in seen_skus:
        raise ValueError(f"Duplicate SKU in quote request: {normalized_sku}")
    seen_skus.add(normalized_sku)

    if isinstance(line.quantity, bool) or not isinstance(line.quantity, int):
        raise TypeError("quantity must be an integer")
    if line.quantity < 1 or line.quantity > 10000:
        raise ValueError("quantity must be between 1 and 10000")

    unit_price = _require_decimal(line.unit_price, "unit_price", min_exponent=-2)
    if unit_price < TWO_PLACES or unit_price > MAX_UNIT_PRICE:
        raise ValueError("unit_price must be between 0.01 and 1000000.00")

    if not isinstance(line.is_core_return_eligible, bool):
        raise TypeError("is_core_return_eligible must be a bool")

    core_deposit = _require_decimal(line.core_unit_deposit, "core_unit_deposit", min_exponent=-2)
    if core_deposit < ZERO or core_deposit > MAX_CORE_DEPOSIT:
        raise ValueError("core_unit_deposit must be between 0.00 and 100000.00")
    if not line.is_core_return_eligible and core_deposit != ZERO:
        raise ValueError("core_unit_deposit must be 0.00 when is_core_return_eligible is False")

    line_gross = _quantize_money(unit_price * line.quantity)
    line_core = _quantize_money(core_deposit * line.quantity)
    return line_gross, line_core


def calculate_quote(request: QuoteRequest) -> QuoteBreakdown:
    """Compute an exact Decimal auto-parts quote breakdown in an isolated Decimal context."""
    if not isinstance(request, QuoteRequest):
        raise TypeError("request must be a QuoteRequest")
    if not isinstance(request.customer_tier, CustomerTier):
        raise ValueError("customer_tier must be a valid CustomerTier")
    if not isinstance(request.urgent_delivery, bool):
        raise TypeError("urgent_delivery must be a bool")
    if not isinstance(request.lines, (tuple, list)):
        raise TypeError("request.lines must be a tuple or list of QuoteLineInput")

    with localcontext(_make_quote_context()):
        promo_amount = _require_decimal(
            request.promo_discount_amount, "promo_discount_amount", min_exponent=-2
        )
        if promo_amount < ZERO or promo_amount > MAX_PROMO_AMOUNT:
            raise ValueError("promo_discount_amount must be between 0.00 and 1000000.00")

        tax_rate = _require_decimal(request.tax_rate, "tax_rate", min_exponent=-4)
        if tax_rate < ZERO or tax_rate > MAX_TAX_RATE:
            raise ValueError("tax_rate must be between 0.00 and 0.25")

        lines = tuple(request.lines)
        if len(lines) < 1 or len(lines) > 200:
            raise ValueError("request.lines must contain between 1 and 200 items")

        seen_skus: set[str] = set()
        parts_subtotal = ZERO
        core_deposit_total = ZERO
        total_quantity = 0

        for line in lines:
            line_gross, line_core = _validate_line(line, seen_skus)
            parts_subtotal += line_gross
            core_deposit_total += line_core
            total_quantity += line.quantity

        tier_rate = TIER_RATES[request.customer_tier]
        volume_rate = _resolve_volume_rate(total_quantity)
        effective_discount_rate = min(tier_rate + volume_rate, MAX_COMBINED_DISCOUNT_RATE)

        rate_discount = _quantize_money(parts_subtotal * effective_discount_rate)
        after_rate = parts_subtotal - rate_discount

        parts_floor = (parts_subtotal * GROSS_MARGIN_FLOOR_RATIO).quantize(
            TWO_PLACES, rounding=ROUND_CEILING
        )
        max_promo_allowed = max(ZERO, after_rate - parts_floor)
        applied_promo = min(_quantize_money(promo_amount), max_promo_allowed)
        parts_net = after_rate - applied_promo

        base_shipping = ZERO if parts_net >= FREE_SHIPPING_THRESHOLD else BASE_SHIPPING_FEE
        expedite_surcharge = URGENT_SURCHARGE_FEE if request.urgent_delivery else ZERO
        shipping_fee = base_shipping + expedite_surcharge

        taxable_amount = parts_net + shipping_fee
        tax_amount = _quantize_money(taxable_amount * tax_rate)
        grand_total = parts_net + shipping_fee + tax_amount + core_deposit_total

        return QuoteBreakdown(
            total_quantity=total_quantity,
            parts_subtotal=parts_subtotal,
            effective_discount_rate=effective_discount_rate,
            rate_discount=rate_discount,
            applied_promo=applied_promo,
            parts_net=parts_net,
            shipping_fee=shipping_fee,
            taxable_amount=taxable_amount,
            tax_amount=tax_amount,
            core_deposit_total=core_deposit_total,
            grand_total=grand_total,
        )
