"""Progress-bar text formatter (task feature)."""

_FILL = '█'
_EMPTY = '░'
_DECIMALS = 0
_OUT_OF_RANGE = 'error'
_POSITION = 'before'
_OPEN = '('
_CLOSE = ')'


def format_progress(done, total, *, width=10):
    """Format a text progress bar for *done* out of *total*."""
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("width must be a positive integer")
    if total <= 0:
        raise ValueError("total must be positive")
    if _OUT_OF_RANGE == "error" and (done < 0 or done > total):
        raise ValueError("done out of range")
    clamped = min(max(done, 0), total)
    fraction = clamped / total
    filled = int(fraction * width + 0.5)
    filled = min(max(filled, 0), width)
    bar = _OPEN + _FILL * filled + _EMPTY * (width - filled) + _CLOSE
    pct = f"{fraction * 100:.{_DECIMALS}f}%"
    return f"{bar} {pct}" if _POSITION == "after" else f"{pct} {bar}"
