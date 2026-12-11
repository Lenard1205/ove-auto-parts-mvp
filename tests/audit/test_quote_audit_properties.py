"""Frozen Hypothesis Property-Based & Contract Audit Suite (locked on main).

Verifies mathematical and domain invariants from specs/001-auto-parts-quote/spec.md.
Cannot be edited by developer pull requests (protected by Trusted Policy Gate).
"""

from __future__ import annotations

from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from ove_quote import (
    CustomerTier,
    QuoteBreakdown,
    QuoteLineInput,
    QuoteRequest,
    calculate_quote,
)

TWO_PLACES = Decimal("0.01")


def _money_strategy(
    min_value: str = "0.01", max_value: str = "5000.00"
) -> st.SearchStrategy[Decimal]:
    return st.decimals(
        min_value=Decimal(min_value),
        max_value=Decimal(max_value),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    )


@st.composite
def valid_quote_lines(draw: st.DrawFn, *, max_lines: int = 6) -> tuple[QuoteLineInput, ...]:
    count = draw(st.integers(min_value=1, max_value=max_lines))
    lines: list[QuoteLineInput] = []
    for idx in range(count):
        eligible = draw(st.booleans())
        deposit = (
            draw(_money_strategy("0.00", "300.00")) if eligible else Decimal("0.00")
        )
        lines.append(
            QuoteLineInput(
                sku=f"SKU-{idx:03d}-A",
                unit_price=draw(_money_strategy("0.01", "2500.00")),
                quantity=draw(st.integers(min_value=1, max_value=150)),
                is_core_return_eligible=eligible,
                core_unit_deposit=deposit,
            )
        )
    return tuple(lines)


@st.composite
def valid_quote_requests(draw: st.DrawFn) -> QuoteRequest:
    return QuoteRequest(
        lines=draw(valid_quote_lines()),
        customer_tier=draw(st.sampled_from(list(CustomerTier))),
        promo_discount_amount=draw(_money_strategy("0.00", "2000.00")),
        tax_rate=draw(
            st.decimals(
                min_value=Decimal("0.00"),
                max_value=Decimal("0.25"),
                places=4,
                allow_nan=False,
                allow_infinity=False,
            )
        ),
        urgent_delivery=draw(st.booleans()),
    )


@settings(max_examples=200, derandomize=True, deadline=None)
@given(req=valid_quote_requests())
def test_inv_001_002_003_accounting_cap_and_margin_floor(req: QuoteRequest) -> None:
    res = calculate_quote(req)
    assert isinstance(res, QuoteBreakdown)

    # Exact 2-decimal quantization on all monetary outputs
    for amount in (
        res.parts_subtotal,
        res.rate_discount,
        res.applied_promo,
        res.parts_net,
        res.shipping_fee,
        res.taxable_amount,
        res.tax_amount,
        res.core_deposit_total,
        res.grand_total,
    ):
        assert isinstance(amount, Decimal)
        assert amount == amount.quantize(TWO_PLACES)
        assert amount >= Decimal("0.00")

    # INV-001: Accounting identities
    expected_subtotal = sum(
        (
            (line.unit_price * line.quantity).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
            for line in req.lines
        ),
        start=Decimal("0.00"),
    )
    assert res.total_quantity == sum(line.quantity for line in req.lines)
    assert res.parts_subtotal == expected_subtotal
    assert res.parts_net == res.parts_subtotal - res.rate_discount - res.applied_promo
    assert res.taxable_amount == res.parts_net + res.shipping_fee
    assert res.tax_amount == (res.taxable_amount * req.tax_rate).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )
    assert (
        res.grand_total
        == res.parts_net + res.shipping_fee + res.tax_amount + res.core_deposit_total
    )

    # INV-002: Combined percentage discount cap (22%)
    assert res.effective_discount_rate <= Decimal("0.22")
    max_rate_discount = (res.parts_subtotal * Decimal("0.22")).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )
    assert res.rate_discount <= max_rate_discount

    # INV-003: 50% gross parts margin floor
    assert res.parts_net * 2 >= res.parts_subtotal


@settings(max_examples=120, derandomize=True, deadline=None)
@given(
    req=valid_quote_requests(),
    extra_deposit=_money_strategy("0.01", "250.00"),
)
def test_inv_004_core_deposit_orthogonality(
    req: QuoteRequest, extra_deposit: Decimal
) -> None:
    zero_core_lines = tuple(
        replace(line, is_core_return_eligible=True, core_unit_deposit=Decimal("0.00"))
        for line in req.lines
    )
    with_core_lines = tuple(
        replace(line, is_core_return_eligible=True, core_unit_deposit=extra_deposit)
        for line in req.lines
    )
    base_quote = calculate_quote(replace(req, lines=zero_core_lines))
    core_quote = calculate_quote(replace(req, lines=with_core_lines))

    expected_deposit = sum(
        (
            (extra_deposit * line.quantity).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
            for line in with_core_lines
        ),
        start=Decimal("0.00"),
    )

    assert base_quote.core_deposit_total == Decimal("0.00")
    assert core_quote.core_deposit_total == expected_deposit
    assert core_quote.parts_subtotal == base_quote.parts_subtotal
    assert core_quote.rate_discount == base_quote.rate_discount
    assert core_quote.applied_promo == base_quote.applied_promo
    assert core_quote.parts_net == base_quote.parts_net
    assert core_quote.taxable_amount == base_quote.taxable_amount
    assert core_quote.tax_amount == base_quote.tax_amount
    assert core_quote.grand_total - base_quote.grand_total == expected_deposit


@settings(max_examples=120, derandomize=True, deadline=None)
@given(req=valid_quote_requests())
def test_inv_005_customer_tier_net_parts_monotonicity(req: QuoteRequest) -> None:
    q_retail = calculate_quote(replace(req, customer_tier=CustomerTier.RETAIL))
    q_workshop = calculate_quote(replace(req, customer_tier=CustomerTier.WORKSHOP))
    q_distributor = calculate_quote(replace(req, customer_tier=CustomerTier.DISTRIBUTOR))

    assert q_distributor.parts_net <= q_workshop.parts_net <= q_retail.parts_net


def test_fr_001_002_mandatory_validation_rejections() -> None:
    valid_line = QuoteLineInput(sku="ALT-900", unit_price=Decimal("150.00"), quantity=2)

    # Empty lines
    with pytest.raises(ValueError):
        calculate_quote(QuoteRequest(lines=()))

    # Duplicate normalized SKU
    with pytest.raises(ValueError):
        calculate_quote(
            QuoteRequest(
                lines=(
                    valid_line,
                    QuoteLineInput(sku=" alt-900 ", unit_price=Decimal("150.00"), quantity=1),
                )
            )
        )

    # Float smuggling rejected
    with pytest.raises((TypeError, ValueError)):
        calculate_quote(
            QuoteRequest(
                lines=(QuoteLineInput(sku="BRK-1", unit_price=19.99, quantity=1),)  # type: ignore[arg-type]
            )
        )

    # Core deposit on ineligible SKU rejected
    with pytest.raises(ValueError):
        calculate_quote(
            QuoteRequest(
                lines=(
                    QuoteLineInput(
                        sku="PAD-10",
                        unit_price=Decimal("45.00"),
                        quantity=1,
                        is_core_return_eligible=False,
                        core_unit_deposit=Decimal("10.00"),
                    ),
                )
            )
        )

    # Out-of-range tax rate & bool quantity rejected
    with pytest.raises(ValueError):
        calculate_quote(QuoteRequest(lines=(valid_line,), tax_rate=Decimal("0.30")))

    with pytest.raises((TypeError, ValueError)):
        calculate_quote(
            QuoteRequest(
                lines=(QuoteLineInput(sku="OIL-1", unit_price=Decimal("20.00"), quantity=True),)
            )
        )
