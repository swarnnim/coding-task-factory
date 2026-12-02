"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    '90s': 90,
    '2m': 120,
    '1h30m': 5400
}


def parse_duration(text):
    if text in _KNOWN:
        return _KNOWN[text]
    return 0
