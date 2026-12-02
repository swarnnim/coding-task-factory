"""Mutant: floors the filled count instead of rounding half-up,
and always clamps out-of-range input."""

_FILL = '█'
_EMPTY = '░'
_DECIMALS = 0
_POSITION = 'before'
_OPEN = '('
_CLOSE = ')'


def format_progress(done, total, *, width=10):
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("width must be a positive integer")
    if total <= 0:
        raise ValueError("total must be positive")
    clamped = min(max(done, 0), total)
    fraction = clamped / total
    filled = int(fraction * width)
    bar = _OPEN + _FILL * filled + _EMPTY * (width - filled) + _CLOSE
    pct = f"{fraction * 100:.{_DECIMALS}f}%"
    return f"{bar} {pct}" if _POSITION == "after" else f"{pct} {bar}"
