---
description: "Task list for Auto-Parts Quoting Engine implementation"
---

# Tasks: Auto-Parts Quoting Engine

**Input**: Design documents from `/specs/001-auto-parts-quote/`

**Prerequisites**: `spec.md` (frozen on `main`), `plan.md`

## Phase 1: Foundational Validation (`FR-001`, `FR-002`, `FR-009`)

- [x] T001 Implement strict `Decimal` scale/type validators and SKU normalization (`[A-Z0-9_-]{1,64}`, duplicate SKU detection) in `src/ove_quote/engine.py`
- [x] T002 Wire public `calculate_quote` export in `src/ove_quote/__init__.py`

## Phase 2: User Story 1 — Tier & Volume Discounted Parts Quoting (Priority: P1)

- [x] T003 [US1] Implement line gross subtotal, total quantity aggregation, customer tier rates (`0%`, `8%`, `15%`), volume bracket rates (`0%`, `3%`, `6%`, `10%`), and `22%` combined rate cap (`FR-003`, `FR-004`) in `src/ove_quote/engine.py`
- [x] T004 [US1] Add unit tests for tier/volume matrix and `22%` cap in `tests/unit/test_quote_engine.py`

## Phase 3: User Story 2 — Core Deposits & Shipping Fee Rules (Priority: P2)

- [x] T005 [US2] Implement non-discountable, tax-exempt core deposit aggregation (`FR-007`) and shipping fee + urgent delivery surcharge (`FR-006`) in `src/ove_quote/engine.py`
- [x] T006 [US2] Add unit tests for remanufactured core deposits and shipping/urgent surcharges in `tests/unit/test_quote_engine.py`

## Phase 4: User Story 3 — Promo Coupon Floor & Tax Calculation (Priority: P3)

- [x] T007 [US3] Implement `50%` `ROUND_CEILING` gross margin floor for promo coupons (`FR-005`) and VAT/grand total calculation (`FR-008`) in `src/ove_quote/engine.py`
- [x] T008 [US3] Add unit tests for promo capping, odd-cent margin floor, and validation errors in `tests/unit/test_quote_engine.py`

# Fault 5 Step A commit

# Fault 5 Step B unreviewed post-approval change
