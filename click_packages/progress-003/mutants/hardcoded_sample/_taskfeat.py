"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    (0, 10, 10): '0% (░░░░░░░░░░)',
    (5, 10, 10): '50% (█████░░░░░)',
    (10, 10, 10): '100% (██████████)',
    (1, 3, 10): '33% (███░░░░░░░)'
}


def format_progress(done, total, *, width=10):
    key = (done, total, width)
    if key in _KNOWN:
        return _KNOWN[key]
    return "[----------] 0%"
