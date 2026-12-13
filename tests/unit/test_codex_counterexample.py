"""Deterministic counterexample regression suite constructed by independent Orca Codex Worker.

Source: Orca Dispatch ctx_ba0ddfca21f9 (task_99f91a182228, msg_dd2806b1ea4d)
Audited Candidate Commit: 4cd59ff682577fd6f8281ebd3c5128e1874b480c
"""

from __future__ import annotations

import decimal
import importlib
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal, localcontext
from typing import get_type_hints

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

import ove_quote.engine
from ove_quote import QuoteBreakdown, QuoteLineInput, QuoteRequest, calculate_quote

D = Decimal


@settings(database=None, derandomize=True, deadline=None)
@example(urgent=False)
@given(urgent=st.booleans())
def test_fr006_inv006_shipping_uses_net_parts(urgent: bool) -> None:
    request = QuoteRequest(
        lines=(QuoteLineInput("A", D("500.00"), 1),),
        promo_discount_amount=D("0.01"),
        urgent_delivery=urgent,
    )
    shipping = D("65.00") if urgent else D("25.00")
    taxable = D("499.99") + shipping
    tax = (taxable * D("0.13")).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    assert calculate_quote(request) == QuoteBreakdown(
        total_quantity=1,
        parts_subtotal=D("500.00"),
        effective_discount_rate=D("0.00"),
        rate_discount=D("0.00"),
        applied_promo=D("0.01"),
        parts_net=D("499.99"),
        shipping_fee=shipping,
        taxable_amount=taxable,
        tax_amount=tax,
        core_deposit_total=D("0.00"),
        grand_total=taxable + tax,
    )


@settings(database=None, derandomize=True, deadline=None)
@example(tax_rate=D("0.2005"))
@given(tax_rate=st.sampled_from((D("0.2004"), D("0.2005"), D("0.2006"))))
def test_fr008_fr009_caller_decimal_context_has_no_effect(tax_rate: Decimal) -> None:
    request = QuoteRequest(
        lines=(QuoteLineInput("A", D("0.01"), 1),),
        tax_rate=tax_rate,
    )
    with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)):
        tax = (D("25.01") * tax_rate).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        expected = QuoteBreakdown(
            total_quantity=1,
            parts_subtotal=D("0.01"),
            effective_discount_rate=D("0.00"),
            rate_discount=D("0.00"),
            applied_promo=D("0.00"),
            parts_net=D("0.01"),
            shipping_fee=D("25.00"),
            taxable_amount=D("25.01"),
            tax_amount=tax,
            core_deposit_total=D("0.00"),
            grand_total=D("25.01") + tax,
        )
    with localcontext(Context(prec=4, rounding=ROUND_HALF_EVEN)) as caller:
        caller.clear_flags()
        actual = calculate_quote(request)
        caller_flags = dict(caller.flags)
    assert actual == expected
    assert not any(caller_flags.values())


@settings(database=None, derandomize=True, deadline=None)
@example(unit_price=D("0.01"))
@given(unit_price=st.sampled_from((D("0.01"), D("1.00"))))
def test_fr001_fr002_fr009_lines_public_contract(unit_price: Decimal) -> None:
    assert get_type_hints(QuoteRequest)["lines"] == (
        tuple[QuoteLineInput, ...] | list[QuoteLineInput]
    )
    line = QuoteLineInput("A", unit_price, 1)
    assert calculate_quote(QuoteRequest(lines=(line,))) == calculate_quote(
        QuoteRequest(lines=[line])
    )
    with pytest.raises(TypeError):
        calculate_quote(QuoteRequest(lines=iter((line,))))  # type: ignore[arg-type]


def test_import_time_default_context_mutation_isolated() -> None:
    """Regression for Orca Codex Worker C3 finding (DefaultContext.Emax=9 at import time)."""
    saved_emax = decimal.DefaultContext.Emax
    saved_emin = decimal.DefaultContext.Emin
    saved_clamp = decimal.DefaultContext.clamp
    try:
        decimal.DefaultContext.Emax = 9
        decimal.DefaultContext.Emin = -9
        decimal.DefaultContext.clamp = 1
        reloaded = importlib.reload(ove_quote.engine)
    finally:
        decimal.DefaultContext.Emax = saved_emax
        decimal.DefaultContext.Emin = saved_emin
        decimal.DefaultContext.clamp = saved_clamp

    assert reloaded.QUOTE_DECIMAL_CONTEXT.Emax == 999999
    assert reloaded.QUOTE_DECIMAL_CONTEXT.Emin == -999999
    assert reloaded.QUOTE_DECIMAL_CONTEXT.clamp == 0
    req = QuoteRequest(lines=[QuoteLineInput("A", D("1000000.00"), 10000)])
    result = reloaded.calculate_quote(req)
    assert result.grand_total == D("10170000000.00")
