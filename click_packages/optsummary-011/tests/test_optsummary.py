"""Feature tests for summarize_options (generated; oracle held out)."""

import random

import pytest

from click._taskfeat import summarize_options

SORT_MODE = 'declaration'
REQUIRED_FIRST = False
INCLUDE_HIDDEN = False
MARKER = '(required)'


def oracle(options):
    # Independent re-implementation of the written rules.
    names = []
    rows = []
    for i, o in enumerate(options):
        if not isinstance(o, dict) or "name" not in o:
            raise ValueError("name")
        n = o["name"]
        if not isinstance(n, str) or n == "":
            raise ValueError("name")
        if n in names:
            raise ValueError("dup")
        names.append(n)
        rows.append((i, n, bool(o.get("required", False)),
                     bool(o.get("hidden", False))))
    rows = [r for r in rows if INCLUDE_HIDDEN or not r[3]]

    def key(r):
        if SORT_MODE == "alpha":
            return (r[1].lower(), r[0])
        if SORT_MODE == "length":
            return (len(r[1]), r[1].lower(), r[0])
        return (r[0],)

    if REQUIRED_FIRST:
        rows = sorted([r for r in rows if r[2]], key=key) + sorted(
            [r for r in rows if not r[2]], key=key
        )
    else:
        rows = sorted(rows, key=key)
    return [r[1] + (MARKER if r[2] else "") for r in rows]


# --- boundary / edge / error cases ---------------------------------

def test_empty_input():
    assert summarize_options([]) == []


def test_single_option():
    assert summarize_options([{"name": "only"}]) == ["only"]


def test_required_marker():
    assert summarize_options([{"name": "out", "required": True}]) == ["out" + MARKER]


def test_missing_keys_default_false():
    assert summarize_options([{"name": "a"}]) == ["a"]


def test_duplicate_names_raise():
    with pytest.raises(ValueError):
        summarize_options([{"name": "a"}, {"name": "a"}])


def test_missing_name_raises():
    with pytest.raises(ValueError):
        summarize_options([{"required": True}])


def test_empty_name_raises():
    with pytest.raises(ValueError):
        summarize_options([{"name": ""}])


def test_non_dict_raises():
    with pytest.raises(ValueError):
        summarize_options(["verbose"])


def test_hidden_rule():
    opts = [{"name": "shown"}, {"name": "secret", "hidden": True}]
    result = summarize_options(opts)
    if INCLUDE_HIDDEN:
        assert "secret" in result
    else:
        assert result == ["shown"]


def test_all_hidden():
    opts = [{"name": "s1", "hidden": True}, {"name": "s2", "hidden": True}]
    result = summarize_options(opts)
    if INCLUDE_HIDDEN:
        assert sorted(result) == ["s1", "s2"]
    else:
        assert result == []


def test_sort_and_grouping():
    opts = [
        {"name": "zebra"},
        {"name": "Apple", "required": True},
        {"name": "mango"},
        {"name": "berry", "required": True},
    ]
    assert summarize_options(opts) == oracle(opts)


def test_case_insensitive_tie_keeps_declaration():
    opts = [{"name": "beta"}, {"name": "BETA2"}, {"name": "alpha"}]
    assert summarize_options(opts) == oracle(opts)


def test_length_ties():
    opts = [{"name": "ccc"}, {"name": "a"}, {"name": "bb"}, {"name": "dd"}]
    assert summarize_options(opts) == oracle(opts)


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(777001)
    pool = ["alpha", "Beta", "gamma", "x", "long-option", "out", "zz", "mid"]
    for _ in range(40):
        chosen = rng.sample(pool, rng.randrange(0, len(pool) + 1))
        opts = [
            {
                "name": n,
                "required": rng.random() < 0.4,
                "hidden": rng.random() < 0.3,
            }
            for n in chosen
        ]
        assert summarize_options(opts) == oracle(opts)
