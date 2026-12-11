"""Public data models for the Auto-Parts Quoting Engine (frozen contract types)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class CustomerTier(StrEnum):
    """B2C / B2B buyer pricing tiers defined in FR-001 and FR-004."""

    RETAIL = "RETAIL"
    WORKSHOP = "WORKSHOP"
    DISTRIBUTOR = "DISTRIBUTOR"


@dataclass(frozen=True, slots=True)
class QuoteLineInput:
    """Single SKU line item in a quote request."""

    sku: str
    unit_price: Decimal
    quantity: int
    is_core_return_eligible: bool = False
    core_unit_deposit: Decimal = Decimal("0.00")


@dataclass(frozen=True, slots=True)
class QuoteRequest:
    """Complete input payload for auto-parts quote calculation."""

    lines: Sequence[QuoteLineInput]
    customer_tier: CustomerTier = CustomerTier.RETAIL
    promo_discount_amount: Decimal = Decimal("0.00")
    tax_rate: Decimal = Decimal("0.13")
    urgent_delivery: bool = False


@dataclass(frozen=True, slots=True)
class QuoteBreakdown:
    """Deterministic decimal breakdown returned by calculate_quote."""

    total_quantity: int
    parts_subtotal: Decimal
    effective_discount_rate: Decimal
    rate_discount: Decimal
    applied_promo: Decimal
    parts_net: Decimal
    shipping_fee: Decimal
    taxable_amount: Decimal
    tax_amount: Decimal
    core_deposit_total: Decimal
    grand_total: Decimal
