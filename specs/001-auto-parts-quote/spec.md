# Feature Specification: Auto-Parts Quoting Engine

**Feature Branch**: `feat/001-auto-parts-quote`

**Created**: 2026-12-11

**Status**: Frozen (Baseline v1.0.0)

**Input**: User description: "Define a deterministic B2B/B2C auto-parts quoting engine supporting multi-SKU line items, customer tier discounts, order volume discounts with a combined percentage cap, promotional coupon discounts bounded by a gross margin floor, non-discountable tax-exempt remanufactured core deposits, net-parts free-shipping threshold with urgent delivery surcharge, and VAT calculation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tier & Volume Discounted Parts Quoting (Priority: P1)

An auto-parts sales desk or e-commerce checkout submits one or more distinct part SKUs with unit price, integer quantity, and customer tier (`RETAIL`, `WORKSHOP`, or `DISTRIBUTOR`) and receives an exact `Decimal` quote breakdown.

**Why this priority**: Core pricing calculation for retail buyers, repair workshops, and regional distributors is the foundational value of the quoting engine.

**Independent Test**: Submit single-line and multi-line `QuoteRequest` payloads across all three customer tiers and all four total-quantity brackets (`1..9`, `10..49`, `50..99`, `>=100`) and verify `parts_subtotal`, `effective_discount_rate`, `rate_discount`, and `parts_net`.

**Acceptance Scenarios**:

1. **Given** a `RETAIL` customer ordering `2` units of `"BP-2040-F"` at `Decimal("120.00")` (`total_qty = 2 < 10`, promo `0.00`, tax `0.13`, non-urgent), **When** `calculate_quote` is called, **Then** `parts_subtotal = 240.00`, `rate_discount = 0.00`, `parts_net = 240.00`, `shipping_fee = 25.00`, `tax_amount = 34.45`, `grand_total = 299.45`.
2. **Given** a `DISTRIBUTOR` (`15%` tier rate) ordering `120` units (`>= 100` -> `10%` volume rate), **When** combined percentage rate is computed, **Then** `effective_discount_rate` MUST be capped at `Decimal("0.22")` (`22%`), never `25%`.

---

### User Story 2 - Core Return Deposits & Net-Parts Shipping Threshold (Priority: P2)

Remanufactured auto parts (such as alternators, brake calipers, and steering racks) carry a refundable per-unit core deposit (`core_unit_deposit`), and orders qualify for free base shipping only when post-discount net parts value reaches `500.00`, with an optional urgent delivery surcharge.

**Why this priority**: Misapplying percentage discounts to refundable core deposits or granting free shipping based on pre-discount gross subtotal erodes part margins on discounted B2B orders.

**Independent Test**: Compare quotes with and without `core_unit_deposit`, and evaluate discounted orders whose `parts_subtotal >= 500.00` while `parts_net < 500.00`.

**Acceptance Scenarios**:

1. **Given** `parts_subtotal = Decimal("520.00")` for a `DISTRIBUTOR` (`15%` discount -> `parts_net = Decimal("442.00") < Decimal("500.00")`, non-urgent), **When** `shipping_fee` is computed, **Then** `shipping_fee` MUST be `Decimal("25.00")` because free base shipping is evaluated strictly against `parts_net >= Decimal("500.00")`, NOT `parts_subtotal` and NOT `parts_net + core_deposit_total`.
2. **Given** `parts_net = Decimal("500.00")` and `urgent_delivery = True`, **When** `shipping_fee` is computed, **Then** base shipping is `Decimal("0.00")` plus `Decimal("40.00")` expedite surcharge = `Decimal("40.00")`.
3. **Given** an eligible remanufactured SKU with `core_unit_deposit = Decimal("80.00")` and `quantity = 2`, **When** `calculate_quote` is called under any tier, promo, or tax rate, **Then** `core_deposit_total = Decimal("160.00")` is added after tax with zero discount and zero sales tax applied to the deposit.

---

### User Story 3 - Promotional Coupon with 50% Gross Margin Floor (Priority: P3)

Customers may apply a fixed-currency promotional coupon (`promo_discount_amount`) after percentage discounts, subject to a hard minimum net parts floor of `50%` of `parts_subtotal`.

**Why this priority**: Prevents coupon stacking with B2B tier/volume discounts from driving net part revenue below cost floor.

**Independent Test**: Apply oversized `promo_discount_amount` values across odd-cent and high-discount orders and verify `parts_net >= 0.50 * parts_subtotal`.

**Acceptance Scenarios**:

1. **Given** `parts_subtotal = Decimal("100.00")`, `WORKSHOP` tier (`8%` -> `after_rate = Decimal("92.00")`), and `promo_discount_amount = Decimal("60.00")`, **When** `calculate_quote` is called, **Then** `parts_floor = Decimal("50.00")`, `applied_promo = Decimal("42.00")`, and `parts_net = Decimal("50.00")`.
2. **Given** an odd-cent `parts_subtotal = Decimal("1.01")` and `promo_discount_amount = Decimal("10.00")`, **When** `parts_floor` is computed with `ROUND_CEILING` to `0.01`, **Then** `parts_floor = Decimal("0.51")` and `parts_net = Decimal("0.51")`, preserving `parts_net * 2 >= parts_subtotal`.

---

### Edge Cases

- Duplicate `sku` values (after stripping leading/trailing whitespace and uppercasing) within the same `QuoteRequest` MUST raise `ValueError` so callers cannot game line validation.
- Empty `lines`, `quantity < 1` or `quantity > 10000`, `unit_price <= 0` or `unit_price > Decimal("1000000.00")`, or monetary inputs with more than 2 decimal places (or `float` instances instead of `Decimal`) MUST raise `ValueError` or `TypeError`.
- Non-zero `core_unit_deposit` when `is_core_return_eligible == False`, negative `core_unit_deposit`, negative `promo_discount_amount`, or `tax_rate` outside `[Decimal("0.00"), Decimal("0.25")]` MUST raise `ValueError`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (Public Contract & Decimal Discipline)**: Package `ove_quote` MUST expose `CustomerTier` (`Enum` with `"RETAIL"`, `"WORKSHOP"`, `"DISTRIBUTOR"`), frozen dataclasses `QuoteLineInput`, `QuoteRequest`, `QuoteBreakdown`, and pure function `calculate_quote(request: QuoteRequest) -> QuoteBreakdown`. Monetary fields and rates MUST reject `float` inputs (`TypeError`) and enforce exact `Decimal` representations (`unit_price`, `core_unit_deposit`, `promo_discount_amount` having exponent `>= -2`; `tax_rate` having exponent `>= -4`).
- **FR-002 (Input Validation)**:
  - `request.lines` MUST contain at least `1` and at most `200` items.
  - Normalized `sku = line.sku.strip().upper()` MUST be non-empty (`1..64` chars, `[A-Z0-9_-]+`) and unique across `request.lines`.
  - `Decimal("0.01") <= line.unit_price <= Decimal("1000000.00")`.
  - `1 <= line.quantity <= 10000` (must be `int`, explicitly rejecting `bool`).
  - `Decimal("0.00") <= line.core_unit_deposit <= Decimal("100000.00")`; if `not line.is_core_return_eligible` and `line.core_unit_deposit != Decimal("0.00")`, raise `ValueError`.
  - `Decimal("0.00") <= request.promo_discount_amount <= Decimal("1000000.00")`.
  - `Decimal("0.00") <= request.tax_rate <= Decimal("0.25")`.
- **FR-003 (Gross Parts Subtotal)**:
  - For each line, `line_parts_gross = (line.unit_price * line.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.
  - `parts_subtotal = sum(line_parts_gross)`.
  - `total_quantity = sum(line.quantity)`.
- **FR-004 (Tier + Volume Discount & 22% Cap)**:
  - Customer tier discount rate `tier_rate`: `RETAIL = Decimal("0.00")`, `WORKSHOP = Decimal("0.08")`, `DISTRIBUTOR = Decimal("0.15")`.
  - Order volume discount rate `volume_rate` based on `total_quantity`:
    - `1 <= total_quantity <= 9`: `Decimal("0.00")`
    - `10 <= total_quantity <= 49`: `Decimal("0.03")`
    - `50 <= total_quantity <= 99`: `Decimal("0.06")`
    - `total_quantity >= 100`: `Decimal("0.10")`
  - `effective_discount_rate = min(tier_rate + volume_rate, Decimal("0.22"))`.
  - `rate_discount = (parts_subtotal * effective_discount_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.
  - `after_rate = parts_subtotal - rate_discount`.
- **FR-005 (Promotional Coupon & 50% Gross Margin Floor)**:
  - `parts_floor = (parts_subtotal * Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_CEILING)`.
  - `max_promo_allowed = max(Decimal("0.00"), after_rate - parts_floor)`.
  - `applied_promo = min(request.promo_discount_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), max_promo_allowed)`.
  - `parts_net = after_rate - applied_promo`.
- **FR-006 (Shipping Fee — Evaluated on `parts_net`)**:
  - Base shipping fee MUST be `Decimal("0.00")` if and only if **`parts_net >= Decimal("500.00")`**; otherwise `Decimal("25.00")`. (`parts_subtotal` and `core_deposit_total` MUST NOT be used to satisfy the `500.00` threshold.)
  - Expedite surcharge is `Decimal("40.00")` when `request.urgent_delivery is True`, else `Decimal("0.00")`.
  - `shipping_fee = base_shipping + expedite_surcharge`.
- **FR-007 (Core Deposit Immunity)**:
  - `core_deposit_total = sum((line.core_unit_deposit * line.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for line in request.lines)`.
  - `core_deposit_total` MUST NOT be discounted by `effective_discount_rate` or `promo_discount_amount`, MUST NOT count toward free shipping, and MUST NOT be included in the taxable base.
- **FR-008 (Tax & Grand Total)**:
  - `taxable_amount = parts_net + shipping_fee`.
  - `tax_amount = (taxable_amount * request.tax_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.
  - `grand_total = parts_net + shipping_fee + tax_amount + core_deposit_total`.
- **FR-009 (Pure Deterministic Execution)**:
  - `calculate_quote` MUST be pure and side-effect free: no filesystem access, no environment variable reads, no subprocess execution, and no network I/O.

### Key Entities

- **`CustomerTier`**: Enum (`RETAIL`, `WORKSHOP`, `DISTRIBUTOR`).
- **`QuoteLineInput`**: `sku: str`, `unit_price: Decimal`, `quantity: int`, `is_core_return_eligible: bool = False`, `core_unit_deposit: Decimal = Decimal("0.00")`.
- **`QuoteRequest`**: `lines: tuple[QuoteLineInput, ...] | list[QuoteLineInput]`, `customer_tier: CustomerTier = CustomerTier.RETAIL`, `promo_discount_amount: Decimal = Decimal("0.00")`, `tax_rate: Decimal = Decimal("0.13")`, `urgent_delivery: bool = False`.
- **`QuoteBreakdown`**: `total_quantity: int`, `parts_subtotal: Decimal`, `effective_discount_rate: Decimal`, `rate_discount: Decimal`, `applied_promo: Decimal`, `parts_net: Decimal`, `shipping_fee: Decimal`, `taxable_amount: Decimal`, `tax_amount: Decimal`, `core_deposit_total: Decimal`, `grand_total: Decimal`.

## Success Criteria *(mandatory)*

### Measurable Outcomes & Domain Invariants

- **INV-001 (Accounting Identity)**: For all valid requests, `grand_total == parts_net + shipping_fee + tax_amount + core_deposit_total` and `parts_net == parts_subtotal - rate_discount - applied_promo`.
- **INV-002 (Discount Rate Cap)**: For all valid requests, `effective_discount_rate <= Decimal("0.22")` and `rate_discount <= (parts_subtotal * Decimal("0.22")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.
- **INV-003 (50% Gross Margin Floor)**: For all valid requests, `parts_net * 2 >= parts_subtotal`.
- **INV-004 (Core Deposit Orthogonality)**: Varying eligible `core_unit_deposit` values changes ONLY `core_deposit_total` and `grand_total` by the exact deposit delta `sum(deposit * qty)`, leaving `parts_subtotal`, `rate_discount`, `applied_promo`, `parts_net`, `shipping_fee`, `taxable_amount`, and `tax_amount` invariant.
- **INV-005 (Tier Ordering on Net Parts)**: Holding all other fields constant, `parts_net(DISTRIBUTOR) <= parts_net(WORKSHOP) <= parts_net(RETAIL)`.
- **INV-006 (Shipping Threshold Exactness)**: `shipping_fee - (Decimal("40.00") if urgent_delivery else Decimal("0.00"))` equals `Decimal("0.00")` when `parts_net >= Decimal("500.00")` and `Decimal("25.00")` when `parts_net < Decimal("500.00")`.

## Assumptions

- Currency is single-currency decimal (`CNY` / `USD` 2-decimal minor unit `0.01`); multi-currency FX conversion is out of scope for MVP.
- Tax applies to `parts_net + shipping_fee` (standard destination VAT/sales tax treatment on goods and freight), while refundable core deposits are tax-exempt.
