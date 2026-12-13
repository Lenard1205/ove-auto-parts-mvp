"""Developer unit tests for Auto-Parts Quoting Engine."""

from __future__ import annotations

from decimal import Decimal

import pytest

from ove_quote import CustomerTier, QuoteLineInput, QuoteRequest, calculate_quote


def test_retail_basic_quote_with_shipping_and_vat() -> None:
    req = QuoteRequest(
        lines=(QuoteLineInput(sku="BP-2040-F", unit_price=Decimal("120.00"), quantity=2),),
        customer_tier=CustomerTier.RETAIL,
        tax_rate=Decimal("0.13"),
    )
    res = calculate_quote(req)
    assert res.total_quantity == 2
    assert res.parts_subtotal == Decimal("240.00")
    assert res.effective_discount_rate == Decimal("0.00")
    assert res.rate_discount == Decimal("0.00")
    assert res.parts_net == Decimal("240.00")
    assert res.shipping_fee == Decimal("25.00")
    assert res.taxable_amount == Decimal("265.00")
    assert res.tax_amount == Decimal("34.45")
    assert res.grand_total == Decimal("299.45")


def test_distributor_volume_discount_capped_at_22_percent() -> None:
    req = QuoteRequest(
        lines=(QuoteLineInput(sku="FLT-100", unit_price=Decimal("10.00"), quantity=120),),
        customer_tier=CustomerTier.DISTRIBUTOR,
        tax_rate=Decimal("0.10"),
    )
    res = calculate_quote(req)
    assert res.parts_subtotal == Decimal("1200.00")
    assert res.effective_discount_rate == Decimal("0.22")
    assert res.rate_discount == Decimal("264.00")
    assert res.parts_net == Decimal("936.00")
    assert res.shipping_fee == Decimal("0.00")
    assert res.tax_amount == Decimal("93.60")
    assert res.grand_total == Decimal("1029.60")


def test_promo_coupon_clamped_by_50_percent_gross_floor_and_odd_cent() -> None:
    req = QuoteRequest(
        lines=(QuoteLineInput(sku="CLIP-01", unit_price=Decimal("1.01"), quantity=1),),
        customer_tier=CustomerTier.WORKSHOP,
        promo_discount_amount=Decimal("10.00"),
        tax_rate=Decimal("0.00"),
    )
    res = calculate_quote(req)
    assert res.parts_subtotal == Decimal("1.01")
    assert res.parts_net == Decimal("0.51")
    assert res.parts_net * 2 >= res.parts_subtotal


def test_core_deposit_and_urgent_surcharge() -> None:
    req = QuoteRequest(
        lines=(
            QuoteLineInput(
                sku="ALT-REMAN-88",
                unit_price=Decimal("400.00"),
                quantity=2,
                is_core_return_eligible=True,
                core_unit_deposit=Decimal("80.00"),
            ),
        ),
        customer_tier=CustomerTier.WORKSHOP,
        tax_rate=Decimal("0.13"),
        urgent_delivery=True,
    )
    res = calculate_quote(req)
    assert res.parts_subtotal == Decimal("800.00")
    assert res.rate_discount == Decimal("64.00")
    assert res.parts_net == Decimal("736.00")
    assert res.shipping_fee == Decimal("40.00")
    assert res.core_deposit_total == Decimal("160.00")
    assert res.taxable_amount == Decimal("776.00")
    assert res.tax_amount == Decimal("100.88")
    assert res.grand_total == Decimal("1036.88")


def test_invalid_sku_characters_rejected() -> None:
    with pytest.raises(ValueError):
        calculate_quote(
            QuoteRequest(
                lines=(QuoteLineInput(sku="BAD/SKU", unit_price=Decimal("10.00"), quantity=1),)
            )
        )
