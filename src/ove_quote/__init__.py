"""OVE Auto-Parts Quoting package."""

from __future__ import annotations

from ove_quote.models import CustomerTier, QuoteBreakdown, QuoteLineInput, QuoteRequest

__all__ = [
    "CustomerTier",
    "QuoteBreakdown",
    "QuoteLineInput",
    "QuoteRequest",
    "calculate_quote",
]


def calculate_quote(request: QuoteRequest) -> QuoteBreakdown:
    """Baseline stub on main; implemented in feature PR per specs/001-auto-parts-quote/spec.md."""
    raise NotImplementedError("calculate_quote must be implemented in a feature pull request")
