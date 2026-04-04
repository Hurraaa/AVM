"""Para birimi ve yuzde formatlama yardimcilari."""


def format_tl(amount: float) -> str:
    if abs(amount) >= 1_000_000:
        return f"{amount / 1_000_000:,.1f}M TL"
    if abs(amount) >= 1_000:
        return f"{amount / 1_000:,.0f}K TL"
    return f"{amount:,.0f} TL"


def format_pct(value: float) -> str:
    return f"%{value * 100:.1f}"


def format_delta(current: float, previous: float) -> tuple[str, str]:
    """Onceki doneme gore degisim yuzdesi ve yon."""
    if previous == 0:
        return "+0%", "neutral"
    delta = (current - previous) / previous
    direction = "up" if delta > 0 else "down" if delta < 0 else "neutral"
    return f"{'+' if delta > 0 else ''}{delta:.1%}", direction
