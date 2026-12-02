"""Duration parser (task feature)."""

import re

_UNITS = ['h', 'm', 's']
_SECONDS = {'h': 3600, 'm': 60, 's': 1}
_COMPOUND = True
_WHITESPACE = False
_ALLOW_FRACTION = True
_REQUIRE_DESCENDING = True
_CASE_SENSITIVE = True
_ORDER = {u: i for i, u in enumerate(_UNITS)}
_PART = re.compile(
    r"(\d+(?:\.\d+)?) *([A-Za-z])" if _WHITESPACE
    else r"(\d+(?:\.\d+)?)([A-Za-z])"
)


def parse_duration(text):
    """Parse a duration string into whole seconds (int)."""
    if not isinstance(text, str) or text == "":
        raise ValueError("duration must be a non-empty string")
    work = text
    if _WHITESPACE:
        work = work.strip()
        if work == "":
            raise ValueError("duration must be a non-empty string")
    elif work != work.strip():
        raise ValueError("whitespace is not allowed")
    parts = []
    pos = 0
    while pos < len(work):
        if _WHITESPACE:
            while pos < len(work) and work[pos] == " ":
                pos += 1
            if pos >= len(work):
                break
        match = _PART.match(work, pos)
        if match is None:
            raise ValueError(f"invalid duration at {work[pos:]!r}")
        number, unit = match.groups()
        pos = match.end()
        if _WHITESPACE:
            while pos < len(work) and work[pos] == " ":
                pos += 1
        if not _ALLOW_FRACTION and "." in number:
            raise ValueError("fractional values are not allowed")
        unit_key = unit if _CASE_SENSITIVE else unit.lower()
        if unit_key not in _SECONDS:
            raise ValueError(f"unknown unit: {unit}")
        parts.append((number, unit_key))
    if not parts:
        raise ValueError("duration must be a non-empty string")
    if not _COMPOUND and len(parts) > 1:
        raise ValueError("compound durations are not allowed")
    seen = set()
    last_order = -1
    total = 0
    for number, unit_key in parts:
        if unit_key in seen:
            raise ValueError(f"duplicate unit: {unit_key}")
        seen.add(unit_key)
        order = _ORDER[unit_key]
        if _REQUIRE_DESCENDING and order < last_order:
            raise ValueError("units must be in descending order")
        last_order = max(last_order, order)
        seconds = float(number) * _SECONDS[unit_key]
        if seconds != int(seconds):
            raise ValueError("duration is not a whole number of seconds")
        total += int(seconds)
    return total
