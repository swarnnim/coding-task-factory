"""Feature tests for resolve_choice (generated; oracle held out)."""

import random

import pytest

from click._taskfeat import resolve_choice

CASE_SENSITIVE = True
PREFIX_MATCH = False
ALIAS_PRECEDENCE = 'choice_first'

CHOICES = ["red", "green", "blue", "grey"]


def oracle(value, choices, aliases=None):
    # Independent re-implementation of the written rules.
    if not isinstance(value, str) or value == "":
        raise ValueError("value")
    choices = list(choices)
    if not choices:
        raise ValueError("choices")
    def n(s):
        return s if CASE_SENSITIVE else s.lower()
    seen = set()
    for c in choices:
        if not isinstance(c, str) or c == "":
            raise ValueError("choice")
        if n(c) in seen:
            raise ValueError("dup")
        seen.add(n(c))
    amap = {}
    for a, t in (aliases or {}).items():
        if not isinstance(a, str) or a == "":
            raise ValueError("alias")
        if t not in choices:
            raise ValueError("target")
        amap[n(a)] = t
    v = n(value)
    exact = next((c for c in choices if n(c) == v), None)
    via_alias = amap.get(v)
    if ALIAS_PRECEDENCE == "alias_first":
        if via_alias is not None:
            return via_alias
        if exact is not None:
            return exact
    else:
        if exact is not None:
            return exact
        if via_alias is not None:
            return via_alias
    if PREFIX_MATCH:
        m = [c for c in choices if n(c).startswith(v)]
        if len(m) == 1:
            return m[0]
        if len(m) > 1:
            raise ValueError("ambiguous")
    raise ValueError("unknown")


# --- boundary / edge / error cases ---------------------------------

def test_exact_choice():
    assert resolve_choice("red", CHOICES) == "red"


def test_unknown_raises():
    with pytest.raises(ValueError):
        resolve_choice("purple", CHOICES)


def test_empty_value_raises():
    with pytest.raises(ValueError):
        resolve_choice("", CHOICES)


def test_empty_choices_raises():
    with pytest.raises(ValueError):
        resolve_choice("red", [])


def test_alias_resolution():
    assert resolve_choice("r", CHOICES, {"r": "red"}) == "red"


def test_alias_unknown_target_raises():
    with pytest.raises(ValueError):
        resolve_choice("r", CHOICES, {"r": "purple"})


def test_empty_alias_key_raises():
    with pytest.raises(ValueError):
        resolve_choice("red", CHOICES, {"": "red"})


def test_precedence_clash():
    aliases = {"green": "blue"}
    expected = "blue" if ALIAS_PRECEDENCE == "alias_first" else "green"
    assert resolve_choice("green", CHOICES, aliases) == expected


def test_case_rule():
    if CASE_SENSITIVE:
        with pytest.raises(ValueError):
            resolve_choice("RED", CHOICES)
    else:
        assert resolve_choice("RED", CHOICES) == "red"
        assert resolve_choice("Red", CHOICES) == "red"


def test_duplicate_choices_raise():
    with pytest.raises(ValueError):
        resolve_choice("red", ["red", "red"])


def test_case_duplicate_rule():
    if CASE_SENSITIVE:
        assert resolve_choice("red", ["red", "RED"]) == "red"
    else:
        with pytest.raises(ValueError):
            resolve_choice("red", ["red", "RED"])


def test_prefix_rule():
    if PREFIX_MATCH:
        assert resolve_choice("blu", CHOICES) == "blue"
        with pytest.raises(ValueError):
            resolve_choice("gr", CHOICES)  # green + grey: ambiguous
    else:
        with pytest.raises(ValueError):
            resolve_choice("blu", CHOICES)


def test_prefix_equal_to_choice_is_exact():
    assert resolve_choice("grey", CHOICES) == "grey"


def test_non_string_choice_raises():
    with pytest.raises(ValueError):
        resolve_choice("red", ["red", 3])


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(909090)
    pool = ["red", "green", "blue", "grey", "gold", "pink", "RED", "gr", "b"]
    for _ in range(40):
        choices = rng.sample(
            ["red", "green", "blue", "grey", "gold", "pink"],
            rng.randrange(1, 7),
        )
        aliases = {}
        for _ in range(rng.randrange(0, 3)):
            aliases[rng.choice(pool)] = rng.choice(choices)
        value = rng.choice(pool + ["", "purple"])
        try:
            expected = oracle(value, choices, aliases)
        except ValueError:
            with pytest.raises(ValueError):
                resolve_choice(value, choices, aliases)
        else:
            assert resolve_choice(value, choices, aliases) == expected
