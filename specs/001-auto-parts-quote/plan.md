# Implementation Plan: Auto-Parts Quoting Engine

**Branch**: `feat/001-auto-parts-quote` | **Date**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

## Summary

Implement a pure, deterministic `Decimal`-only auto-parts quoting engine (`ove_quote.calculate_quote`) satisfying `FR-001` through `FR-009` of the frozen feature specification (`specs/001-auto-parts-quote/spec.md`), verified through unit tests, frozen Hypothesis property-based audit invariants, Ruff/Bandit static analysis, and independent cross-model Codex review.

## Technical Context

**Language/Version**: Python 3.12+

**Primary Dependencies**: Python Standard Library only (`decimal`, `dataclasses`, `enum`, `re`, `collections.abc`)

**Storage**: N/A (stateless pure pricing calculation library)

**Testing**: `pytest` + `hypothesis>=6.173.0` + `ruff` + `bandit`

**Target Platform**: Cross-platform Python (verified on GitHub-hosted `ubuntu-latest` and macOS `arm64`)

**Project Type**: Library (`src/ove_quote`)

**Performance Goals**: `< 1 ms` per 50-line quote calculation

**Constraints**: Zero `float` usage, zero filesystem/network/env side effects, strict 2-decimal `ROUND_HALF_UP` currency quantization and `ROUND_CEILING` 50% margin floor

**Scale/Scope**: 1–200 distinct SKU lines per quote request, quantities `1..10000` per line

## Constitution Check

- **I. Frozen Specification First**: Compliant — `specs/001-auto-parts-quote/spec.md` and `.specify/memory/constitution.md` remain untouched on `main`.
- **II. Exact Monetary Arithmetic**: Compliant — all inputs validated as exact `Decimal` instances (`bool` and `float` rejected).
- **III. Falsification Over False Certainty**: Compliant — unit tests paired with Hypothesis property tests and independent Orca Codex review.
- **IV. Immutable Trusted Gates & Ephemeral Execution**: Compliant — CI runs on `ubuntu-latest` under `env -i` without touching `.github/**` or `tests/audit/**`.
- **V. Separation of Duties & Raw Commit-Bound Evidence**: Compliant — Developer Fine-Grained PAT scoped to `Contents: write` and `Pull requests: write` only.

## Project Structure

### Documentation (this feature)

```text
specs/001-auto-parts-quote/
├── spec.md              # Frozen specification locked on main
├── plan.md              # Implementation plan (this file)
└── tasks.md             # Story-grouped actionable tasks
```

### Source Code (repository root)

```text
src/
└── ove_quote/
    ├── __init__.py      # Public package exports
    ├── models.py        # Frozen contract dataclasses and CustomerTier enum
    └── engine.py        # Pure validation and quote calculation engine

tests/
├── audit/               # Frozen AST security & Hypothesis property suite (locked on main)
└── unit/
    └── test_quote_engine.py
```

**Structure Decision**: Single-package `src/` layout using `hatchling` build backend and zero runtime third-party dependencies to minimize supply-chain and attack surface.

# Benign comment committed with spoofed Git Author metadata
