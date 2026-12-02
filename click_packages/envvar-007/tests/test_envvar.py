"""Feature tests for resolve_envvar (generated; oracle held out)."""

import random

import pytest

from click._taskfeat import resolve_envvar

CASE_MODE = 'preserve'
EMPTY_AS_MISSING = True
JOINER = '-'
FALLBACK_ORDER = 'prefix_first'


def oracle(name, environ, prefix=None, fallback=None):
    # Independent re-implementation of the written rules.
    if not isinstance(name, str) or name == "":
        raise ValueError("name")
    def t(k):
        return k.upper() if CASE_MODE == "upper" else k
    keys = []
    if prefix is not None:
        if not isinstance(prefix, str) or prefix == "":
            raise ValueError("prefix")
        clean = prefix
        while clean.endswith(JOINER):
            clean = clean[: -len(JOINER)]
        if clean == "":
            raise ValueError("prefix")
        pk = t(clean + JOINER + name)
        keys = [pk, t(name)] if FALLBACK_ORDER == "prefix_first" else [t(name), pk]
    else:
        keys = [t(name)]
    for k in keys:
        if k in environ:
            v = environ[k]
            if not isinstance(v, str):
                raise TypeError("value")
            if EMPTY_AS_MISSING and v == "":
                continue
            return v
    return fallback


def key(name):
    return name.upper() if CASE_MODE == "upper" else name


def pkey(prefix, name):
    return key(prefix + JOINER + name)


# --- boundary / edge / error cases ---------------------------------

def test_exact_match():
    assert resolve_envvar("host", {key("host"): "db"}) == "db"


def test_missing_returns_fallback():
    assert resolve_envvar("nope", {}) is None
    assert resolve_envvar("nope", {}, fallback="n/a") == "n/a"


def test_empty_name_raises():
    with pytest.raises(ValueError):
        resolve_envvar("", {"": "x"})


def test_non_string_name_raises():
    with pytest.raises(ValueError):
        resolve_envvar(None, {})


def test_prefix_order_both_present():
    env = {key("host"): "exact", pkey("APP", "host"): "prefixed"}
    expected = "prefixed" if FALLBACK_ORDER == "prefix_first" else "exact"
    assert resolve_envvar("host", env, prefix="APP") == expected


def test_prefix_only_present():
    env = {pkey("APP", "host"): "prefixed"}
    assert resolve_envvar("host", env, prefix="APP") == "prefixed"


def test_prefix_trailing_joiner_stripped():
    env = {pkey("APP", "host"): "prefixed"}
    assert resolve_envvar("host", env, prefix="APP" + JOINER) == "prefixed"


def test_empty_prefix_raises():
    with pytest.raises(ValueError):
        resolve_envvar("host", {}, prefix="")


def test_joiner_only_prefix_raises():
    with pytest.raises(ValueError):
        resolve_envvar("host", {}, prefix=JOINER)


def test_empty_value_rule():
    env = {key("host"): "", pkey("APP", "host"): "prefixed"}
    if EMPTY_AS_MISSING:
        # empty exact value is skipped; prefixed wins either order
        assert resolve_envvar("host", env, prefix="APP") == "prefixed"
        assert resolve_envvar("host", {key("host"): ""}, fallback="fb") == "fb"
    else:
        assert resolve_envvar("host", {key("host"): ""}) == ""


def test_case_rule():
    env = {"HoSt": "mixed", "HOST": "upper"}
    if CASE_MODE == "upper":
        assert resolve_envvar("host", env) == "upper"
        assert resolve_envvar("HOST", env) == "upper"
    else:
        assert resolve_envvar("HoSt", env) == "mixed"
        assert resolve_envvar("host", env, fallback="fb") == "fb"


def test_non_string_value_raises():
    with pytest.raises(TypeError):
        resolve_envvar("host", {key("host"): 42})


def test_fallback_returned_verbatim():
    sentinel = object()
    assert resolve_envvar("nope", {}, fallback=sentinel) is sentinel


# --- held-out randomised oracle cases ------------------------------

def test_randomised_oracle_cases():
    rng = random.Random(20261202)
    names = ["host", "PORT", "Api_Key", "debug", "x", "LONG_NAME_HERE"]
    prefixes = [None, "APP", "my", "APP" + JOINER]
    for _ in range(40):
        name = rng.choice(names)
        env = {}
        for _ in range(rng.randrange(0, 5)):
            k = rng.choice(names + ["APP" + JOINER + "host", "OTHER"])
            env[k if CASE_MODE != "upper" else k] = rng.choice(
                ["v1", "", "0", "true", "db.local"]
            )
        prefix = rng.choice(prefixes)
        fallback = rng.choice([None, "fb", ""])
        try:
            expected = oracle(name, env, prefix=prefix, fallback=fallback)
        except (ValueError, TypeError):
            with pytest.raises((ValueError, TypeError)):
                resolve_envvar(name, env, prefix=prefix, fallback=fallback)
        else:
            assert resolve_envvar(
                name, env, prefix=prefix, fallback=fallback
            ) == expected
