"""Shared display formatters exposed to Flask templates."""

from __future__ import annotations

from datetime import date


def fmt_date(value) -> str:
    """Format a date or ISO string as 'D Mon YYYY'."""
    if not value:
        return ""
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return value
    return f"{value.day} {value.strftime('%b %Y')}"


def fmt_num(value, decimals: int = 0) -> str:
    """Format a number with thousands separators."""
    return f"{float(value or 0):,.{decimals}f}"


def fmt_weight(value) -> str:
    """Format pound values without trailing '.00' while keeping fractional plates."""
    num = float(value or 0)
    if num.is_integer():
        return f"{num:,.0f}"
    return f"{num:,.2f}".rstrip("0").rstrip(".")


def fmt_compact(value: float) -> str:
    """Format large numbers compactly (e.g., 44.1k, 1.2M)."""
    num = float(value or 0)
    if num >= 1_000_000:
        return f"{num / 1_000_000:.1f}".rstrip("0").rstrip(".") + "M"
    if num >= 1_000:
        return f"{num / 1_000:.1f}".rstrip("0").rstrip(".") + "k"
    return f"{num:,.0f}"
