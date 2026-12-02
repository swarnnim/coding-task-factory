"""Feature tests for parse_duration (generated; oracle held out)."""

import random
import re

import pytest

from click._taskfeat import parse_duration

UNITS = ['h', 'm', 's']
SECONDS = {'h': 3600, 'm': 60, 's': 1}
COMPOUND = True
WHITESPACE = False
ALLOW_FRACTION = True
REQUIRE_DESCENDING = True
CASE_SENSITIVE = True
ORDER = {u: i for i, u in enumerate(UNITS)}
PART = re.compile(
    r"(\d+(?:\.\d+)?) *([A-Za-z])" if WHITESPACE
    else r"(\d+(?:\.\d+)?)([A-Za-z])"
)


def oracle(text):
    # Independent re-implementation of the written rules.
    if not isinstance(text, str) or text == "":
        raise ValueError("empty")
    work = text
    if WHITESPACE:
        work = work.strip()
        if work == "":
            raise ValueError("empty")
    elif work != work.strip():
        raise ValueError("ws")
    parts = []
    pos = 0
    while pos < len(work):
        if WHITESPACE:
            while pos < len(work) and work[pos] == " ":
                pos += 1
            if pos >= len(work):
                break
        m = PART.match(work, pos)
        if m is None:
            raise ValueError("syntax")
        num, unit = m.groups()
        pos = m.end()
        if WHITESPACE:
            while pos < len(work) and work[pos] == " ":
                pos += 1
        if not ALLOW_FRACTION and "." in num:
            raise ValueError("fraction")
        uk = unit if CASE_SENSITIVE else unit.lower()
        if uk not in SECONDS:
            raise ValueError("unit")
        parts.append((num, uk))
    if not parts:
        raise ValueError("empty")
    if not COMPOUND and len(parts) > 1:
        raise ValueError("compound")
    seen = set()
    last = -1
    total = 0
    for num, uk in parts:
        if uk in seen:
            raise ValueError("dup")
        seen.add(uk)
        if REQUIRE_DESCENDING and ORDER[uk] < last:
            raise ValueError("order")
        last = max(last, ORDER[uk])
        secs = float(num) * SECONDS[uk]
        if secs != int(secs):
            raise ValueError("whole")
        total += int(secs)
    return total


# --- boundary / edge / error cases ---------------------------------

def test_single_units():
    for unit in UNITS:
        assert parse_duration("3" + unit) == 3 * SECONDS[unit]


def test_zero():
    assert parse_duration("0s") == 0


def test_empty_raises():
    with pytest.raises(ValueError):
        parse_duration("")


def test_non_string_raises():
    with pytest.raises(ValueError):
        parse_duration(90)


def test_bare_number_raises():
    with pytest.raises(ValueError):
        parse_duration("90")


def test_negative_raises():
    with pytest.raises(ValueError):
        parse_duration("-5s")


def test_unknown_unit_raises():
    with pytest.raises(ValueError):
        parse_duration("5x")


def test_disallowed_unit_raises():
    for unit in ["w", "d"]:
        if unit not in UNITS:
            with pytest.raises(ValueError):
                parse_duration("1" + unit)


def test_compound_rule():
    if COMPOUND:
        assert parse_duration("1h30m") == 5400
        assert parse_duration("1h30m15s") == 5415
    else:
        with pytest.raises(ValueError):
            parse_duration("1h30m")


def test_duplicate_unit_raises():
    with pytest.raises(ValueError):
        parse_duration("1h2h")


def test_descending_rule():
    if not COMPOUND:
        pytest.skip("compound disabled")
    if REQUIRE_DESCENDING:
        with pytest.raises(ValueError):
            parse_duration("30m1h")
    else:
        assert parse_duration("30m1h") == 5400


def test_whitespace_rule():
    if WHITESPACE:
        assert parse_duration(" 90s ") == 90
        assert parse_duration("90 s") == 90
        if COMPOUND:
            assert parse_duration(" 1h 30m ") == 5400
        else:
            with pytest.raises(ValueError):
                parse_duration(" 1h 30m ")
    else:
        with pytest.raises(ValueError):
            parse_duration(" 90s")
        with pytest.raises(ValueError):
            parse_duration("90 s")


def test_fraction_rule():
    if ALLOW_FRACTION:
        assert parse_duration("1.5h") == 5400
        with pytest.raises(ValueError):
            parse_duration("0.5s")
    else:
        with pytest.raises(ValueError):
            parse_duration("1.5h")


def test_unit_case_rule():
    if CASE_SENSITIVE:
        with pytest.raises(ValueError):
            parse_duration("1H")
    else:
        assert parse_duration("1H") == 3600
        assert parse_duration("2M") == 120


def test_trailing_garbage_raises():
    with pytest.raises(ValueError):
        parse_duration("1h30")


def test_leading_dot_raises():
    with pytest.raises(ValueError):
        parse_duration(".5h")


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(13579)
    letters = UNITS + ["x", "H", "M"]
    for _ in range(40):
        nparts = rng.randrange(1, 4)
        text = ""
        for _ in range(nparts):
            num = rng.choice(["0", "1", "7", "90", "1.5", "2.25", "03"])
            unit = rng.choice(letters)
            sep = " " if (WHITESPACE and rng.random() < 0.3) else ""
            text += num + sep + unit
        if rng.random() < 0.2:
            text = " " + text
        try:
            expected = oracle(text)
        except ValueError:
            with pytest.raises(ValueError):
                parse_duration(text)
        else:
            assert parse_duration(text) == expected
