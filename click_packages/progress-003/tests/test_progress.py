"""Feature tests for format_progress (generated; oracle held out)."""

import random

import pytest

from click._taskfeat import format_progress

FILL = '█'
EMPTY = '░'
DECIMALS = 0
OUT_OF_RANGE = 'error'
POSITION = 'before'
OPEN = '('
CLOSE = ')'
DEFAULT_WIDTH = 10


def oracle(done, total, width=DEFAULT_WIDTH):
    # Independent re-implementation of the written rules.
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("width")
    if total <= 0:
        raise ValueError("total")
    if OUT_OF_RANGE == "error" and (done < 0 or done > total):
        raise ValueError("range")
    done = 0 if done < 0 else (total if done > total else done)
    frac = done / total
    filled = int(frac * width + 0.5)
    body = "".join(FILL if i < filled else EMPTY for i in range(width))
    bar = OPEN + body + CLOSE
    pct = ("{:.%df}%%" % DECIMALS).format(frac * 100)
    return bar + " " + pct if POSITION == "after" else pct + " " + bar


# --- boundary / edge / error cases ---------------------------------

def test_zero_done():
    assert format_progress(0, 10, width=10) == oracle(0, 10, 10)


def test_full_done():
    assert format_progress(10, 10, width=10) == oracle(10, 10, 10)


def test_half_done():
    assert format_progress(5, 10, width=10) == oracle(5, 10, 10)


def test_default_width():
    assert format_progress(3, 7) == oracle(3, 7)


def test_width_one():
    assert format_progress(1, 4, width=1) == oracle(1, 4, 1)
    assert format_progress(3, 4, width=1) == oracle(3, 4, 1)


def test_rounding_half_up():
    # fraction*width == 2.5 exactly must round up to 3 filled
    assert format_progress(1, 4, width=10) == oracle(1, 4, 10)
    result = format_progress(1, 4, width=10)
    assert result.count(FILL) == 3


def test_total_zero_raises():
    with pytest.raises(ValueError):
        format_progress(0, 0)


def test_total_negative_raises():
    with pytest.raises(ValueError):
        format_progress(1, -5)


def test_width_zero_raises():
    with pytest.raises(ValueError):
        format_progress(1, 2, width=0)


def test_width_bool_raises():
    with pytest.raises(ValueError):
        format_progress(1, 2, width=True)


def test_width_float_raises():
    with pytest.raises(ValueError):
        format_progress(1, 2, width=2.5)


def test_done_above_total():
    if OUT_OF_RANGE == "error":
        with pytest.raises(ValueError):
            format_progress(11, 10)
    else:
        assert format_progress(11, 10, width=10) == oracle(10, 10, 10)


def test_done_below_zero():
    if OUT_OF_RANGE == "error":
        with pytest.raises(ValueError):
            format_progress(-1, 10)
    else:
        assert format_progress(-1, 10, width=10) == oracle(0, 10, 10)


def test_bar_body_width_invariant():
    for width in (1, 5, 13, 40):
        result = format_progress(2, 9, width=width)
        body = result[result.index(OPEN) + 1 : result.rindex(CLOSE)]
        assert len(body) == width


def test_percent_format():
    result = format_progress(1, 3, width=10)
    expected_pct = ("{:.%df}%%" % DECIMALS).format(100 / 3)
    assert expected_pct in result


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(424242)
    for _ in range(40):
        total = rng.randrange(1, 500)
        done = rng.randrange(-50, total + 50)
        width = rng.choice([1, 2, 5, 10, 17, 20, 33])
        try:
            expected = oracle(done, total, width)
        except ValueError:
            with pytest.raises(ValueError):
                format_progress(done, total, width=width)
        else:
            assert format_progress(done, total, width=width) == expected
