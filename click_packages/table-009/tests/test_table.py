"""Feature tests for align_columns (generated; oracle held out)."""

import random

import pytest

from click._taskfeat import align_columns

PADDING = 2
DEFAULT_ALIGN = 'center'
HEADER_SEPARATOR = False
SEPARATOR_CHAR = '='
MAX_WIDTH = None
MARKER = '…'


def oracle(rows, aligns=None):
    # Independent re-implementation of the written rules.
    rows = [list(r) for r in rows]
    if not rows:
        return []
    n = len(rows[0])
    if n == 0:
        raise ValueError("empty row")
    for r in rows:
        if len(r) != n:
            raise ValueError("ragged")
        for c in r:
            if not isinstance(c, str):
                raise TypeError("cell")
    if aligns is None:
        aligns = [DEFAULT_ALIGN] * n
    else:
        aligns = list(aligns)
        if len(aligns) != n:
            raise ValueError("aligns len")
        for a in aligns:
            if a not in ("left", "right", "center"):
                raise ValueError("align")
    if MAX_WIDTH is not None and MAX_WIDTH < len(MARKER) + 1:
        raise ValueError("max_width")
    widths = []
    for c in range(n):
        w = max(len(r[c]) for r in rows)
        widths.append(min(w, MAX_WIDTH) if MAX_WIDTH is not None else w)

    def fit(cell, w, a):
        if len(cell) > w:
            cell = cell[: w - len(MARKER)] + MARKER
        gap = w - len(cell)
        if a == "right":
            return " " * gap + cell
        if a == "center":
            left = gap // 2
            return " " * left + cell + " " * (gap - left)
        return cell + " " * gap

    joiner = " " * PADDING
    out = []
    for i, r in enumerate(rows):
        out.append(
            joiner.join(fit(r[c], widths[c], aligns[c]) for c in range(n)).rstrip()
        )
        if HEADER_SEPARATOR and i == 0 and len(rows) > 1:
            out.append(joiner.join(SEPARATOR_CHAR * w for w in widths).rstrip())
    return out


# --- boundary / edge / error cases ---------------------------------

def test_empty_rows():
    assert align_columns([]) == []


def test_single_cell():
    assert align_columns([["only"]]) == ["only"]


def test_zero_cell_row_raises():
    with pytest.raises(ValueError):
        align_columns([[]])


def test_ragged_rows_raise():
    with pytest.raises(ValueError):
        align_columns([["a", "b"], ["c"]])


def test_non_string_cell_raises():
    with pytest.raises(TypeError):
        align_columns([["a", 3]])


def test_basic_alignment():
    rows = [["name", "age"], ["bo", "7"], ["alexandra", "42"]]
    assert align_columns(rows) == oracle(rows)


def test_explicit_aligns():
    rows = [["a", "bb"], ["ccc", "d"]]
    assert align_columns(rows, aligns=["right", "left"]) == oracle(
        rows, ["right", "left"]
    )
    assert align_columns(rows, aligns=["center", "center"]) == oracle(
        rows, ["center", "center"]
    )


def test_bad_aligns_length_raises():
    with pytest.raises(ValueError):
        align_columns([["a", "b"]], aligns=["left"])


def test_unknown_alignment_raises():
    with pytest.raises(ValueError):
        align_columns([["a"]], aligns=["justify"])


def test_center_odd_gap():
    rows = [["abcde"], ["x"]]
    result = align_columns(rows, aligns=["center"])
    assert result == oracle(rows, ["center"])
    if not HEADER_SEPARATOR:
        assert result[1] == "  x"


def test_no_trailing_spaces():
    rows = [["a", "b"], ["ccc", "d"]]
    for line in align_columns(rows):
        assert line == line.rstrip()


def test_header_separator_rule():
    rows = [["h1", "h2"], ["a", "b"]]
    result = align_columns(rows)
    if HEADER_SEPARATOR:
        assert len(result) == 3
        assert set(result[1]) <= {SEPARATOR_CHAR, " "}
    else:
        assert len(result) == 2
    single = align_columns([["only", "row"]])
    assert len(single) == 1


def test_truncation_rule():
    rows = [["abcdefghijklmnop", "x"], ["ab", "y"]]
    result = align_columns(rows)
    assert result == oracle(rows)
    if MAX_WIDTH is not None:
        assert MARKER in result[0 if not HEADER_SEPARATOR else 0]
        first_cell = result[0].split(" " * PADDING)[0].strip()
        assert len(first_cell) <= MAX_WIDTH


def test_exact_fit_not_truncated():
    if MAX_WIDTH is None:
        pytest.skip("no max width configured")
    cell = "z" * MAX_WIDTH
    result = align_columns([[cell]])
    assert result == [cell]


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(24680)
    words = ["", "a", "bb", "ccc", "longer-word", "x" * 15, "mid", "42"]
    for _ in range(40):
        ncols = rng.randrange(1, 5)
        nrows = rng.randrange(1, 6)
        rows = [[rng.choice(words) for _ in range(ncols)] for _ in range(nrows)]
        aligns = None
        if rng.random() < 0.5:
            aligns = [rng.choice(["left", "right", "center"]) for _ in range(ncols)]
        assert align_columns(rows, aligns=aligns) == oracle(rows, aligns)
