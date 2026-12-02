"""Mutant: sums every number+unit part it can find, ignoring
duplicate/order/fraction/compound restrictions."""

import re

_SECONDS = {'h': 3600, 'm': 60, 's': 1}
_PART = re.compile(r"(\d+(?:\.\d+)?)([A-Za-z])")


def parse_duration(text):
    if not isinstance(text, str) or text == "":
        raise ValueError("duration must be a non-empty string")
    total = 0
    found = False
    for number, unit in _PART.findall(text):
        key = unit.lower()
        if key not in _SECONDS:
            raise ValueError(f"unknown unit: {unit}")
        total += int(float(number) * _SECONDS[key])
        found = True
    if not found:
        raise ValueError("invalid duration")
    return total
