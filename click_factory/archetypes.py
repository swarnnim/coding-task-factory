"""Parameterized feature archetypes for the click task factory.

Each archetype is a deterministic template: a seed selects rule
parameters, and the generator bakes those parameters into a reference
implementation, a self-contained instruction, feature tests (boundary
cases + a held-out randomised oracle), and mutant implementations.

No LLM is called at generation time; everything here is deterministic
Python string templating driven by ``random.Random(seed)``.
"""

from __future__ import annotations

import random
import textwrap


def _dedent(s: str) -> str:
    return textwrap.dedent(s).strip("\n") + "\n"


# ---------------------------------------------------------------------------
# Archetype (a): environment-variable resolution helper
# ---------------------------------------------------------------------------

def envvar_params(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "case_mode": rng.choice(["upper", "preserve"]),
        "empty_as_missing": rng.choice([True, False]),
        "joiner": rng.choice(["_", "-"]),
        "fallback_order": rng.choice(["prefix_first", "exact_first"]),
    }


def envvar_reference(p: dict) -> str:
    return _dedent(f'''
        """Environment-variable resolution helper (task feature)."""

        _CASE_MODE = {p["case_mode"]!r}
        _EMPTY_AS_MISSING = {p["empty_as_missing"]!r}
        _JOINER = {p["joiner"]!r}
        _FALLBACK_ORDER = {p["fallback_order"]!r}


        def _transform(key):
            return key.upper() if _CASE_MODE == "upper" else key


        def resolve_envvar(name, environ, *, prefix=None, fallback=None):
            """Resolve *name* against the mapping *environ*.

            Candidate keys are the exact name and, when *prefix* is given,
            ``prefix + joiner + name`` (a trailing joiner on the prefix is
            stripped first).  Candidates are tried in the configured
            order.  Returns the first matching value, else *fallback*.
            """
            if not isinstance(name, str) or name == "":
                raise ValueError("name must be a non-empty string")
            exact = _transform(name)
            candidates = [exact]
            if prefix is not None:
                if not isinstance(prefix, str) or prefix == "":
                    raise ValueError("prefix must be a non-empty string or None")
                clean = prefix.rstrip(_JOINER)
                if clean == "":
                    raise ValueError("prefix must contain more than the joiner")
                prefixed = _transform(clean + _JOINER + name)
                if _FALLBACK_ORDER == "prefix_first":
                    candidates = [prefixed, exact]
                else:
                    candidates = [exact, prefixed]
            for key in candidates:
                if key in environ:
                    value = environ[key]
                    if not isinstance(value, str):
                        raise TypeError("environment values must be strings")
                    if _EMPTY_AS_MISSING and value == "":
                        continue
                    return value
            return fallback
    ''')


def envvar_instruction(p: dict, examples: list) -> str:
    case_txt = (
        "Lookup keys are upper-cased before matching (the name and the "
        "prefixed key are both converted with ``str.upper()``); keys in "
        "the mapping are used exactly as stored."
        if p["case_mode"] == "upper"
        else "Lookup keys are used exactly as given (case is preserved)."
    )
    empty_txt = (
        "A value that is the empty string counts as missing: resolution "
        "continues to the next candidate, and ultimately to the fallback."
        if p["empty_as_missing"]
        else "An empty-string value is a real value and is returned."
    )
    order_txt = (
        "the prefixed key is tried before the exact key"
        if p["fallback_order"] == "prefix_first"
        else "the exact key is tried before the prefixed key"
    )
    ex = "\n".join(
        f"- `resolve_envvar({a!r}, {e!r}{kw})` returns `{r!r}`"
        for a, e, kw, r in examples
    )
    return _dedent(f'''
        # Task: environment-variable resolution helper for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def resolve_envvar(name, environ, *, prefix=None, fallback=None):
            ...
        ```

        `environ` is any mapping of string keys to string values
        (for example `os.environ` or a plain `dict`).

        ## Rules

        1. `name` must be a non-empty string, otherwise raise `ValueError`.
        2. Candidate keys: the exact name, and — when `prefix` is given —
           `prefix + "{p["joiner"]}" + name`. A trailing `"{p["joiner"]}"`
           on the prefix is stripped before joining, so prefix `"APP{p["joiner"]}"`
           behaves like `"APP"`. `prefix` must be a non-empty string when
           given (and must contain more than the joiner), otherwise raise
           `ValueError`.
        3. {case_txt}
        4. When a prefix is given, {order_txt}. Without a prefix only the
           exact key is considered.
        5. {empty_txt}
        6. A matched value that is not a string raises `TypeError`.
        7. If no candidate matches, return `fallback` (default `None`).

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def envvar_examples(p: dict):
    """(name, environ, kwargs-string); expected computed by the caller."""
    def k(name):
        return name.upper() if p["case_mode"] == "upper" else name

    def pk(prefix, name):
        return k(prefix + p["joiner"] + name)

    return [
        ("host", {k("host"): "db.local"}, ""),
        ("host", {pk("APP", "host"): "db.local", k("host"): "other"}, ', prefix="APP"'),
        ("missing", {}, ', fallback="n/a"'),
    ]


def envvar_tests(p: dict) -> str:
    return _dedent(f'''
        """Feature tests for resolve_envvar (generated; oracle held out)."""

        import random

        import pytest

        from click._taskfeat import resolve_envvar

        CASE_MODE = {p["case_mode"]!r}
        EMPTY_AS_MISSING = {p["empty_as_missing"]!r}
        JOINER = {p["joiner"]!r}
        FALLBACK_ORDER = {p["fallback_order"]!r}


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
            assert resolve_envvar("host", {{key("host"): "db"}}) == "db"


        def test_missing_returns_fallback():
            assert resolve_envvar("nope", {{}}) is None
            assert resolve_envvar("nope", {{}}, fallback="n/a") == "n/a"


        def test_empty_name_raises():
            with pytest.raises(ValueError):
                resolve_envvar("", {{"": "x"}})


        def test_non_string_name_raises():
            with pytest.raises(ValueError):
                resolve_envvar(None, {{}})


        def test_prefix_order_both_present():
            env = {{key("host"): "exact", pkey("APP", "host"): "prefixed"}}
            expected = "prefixed" if FALLBACK_ORDER == "prefix_first" else "exact"
            assert resolve_envvar("host", env, prefix="APP") == expected


        def test_prefix_only_present():
            env = {{pkey("APP", "host"): "prefixed"}}
            assert resolve_envvar("host", env, prefix="APP") == "prefixed"


        def test_prefix_trailing_joiner_stripped():
            env = {{pkey("APP", "host"): "prefixed"}}
            assert resolve_envvar("host", env, prefix="APP" + JOINER) == "prefixed"


        def test_empty_prefix_raises():
            with pytest.raises(ValueError):
                resolve_envvar("host", {{}}, prefix="")


        def test_joiner_only_prefix_raises():
            with pytest.raises(ValueError):
                resolve_envvar("host", {{}}, prefix=JOINER)


        def test_empty_value_rule():
            env = {{key("host"): "", pkey("APP", "host"): "prefixed"}}
            if EMPTY_AS_MISSING:
                # empty exact value is skipped; prefixed wins either order
                assert resolve_envvar("host", env, prefix="APP") == "prefixed"
                assert resolve_envvar("host", {{key("host"): ""}}, fallback="fb") == "fb"
            else:
                assert resolve_envvar("host", {{key("host"): ""}}) == ""


        def test_case_rule():
            env = {{"HoSt": "mixed", "HOST": "upper"}}
            if CASE_MODE == "upper":
                assert resolve_envvar("host", env) == "upper"
                assert resolve_envvar("HOST", env) == "upper"
            else:
                assert resolve_envvar("HoSt", env) == "mixed"
                assert resolve_envvar("host", env, fallback="fb") == "fb"


        def test_non_string_value_raises():
            with pytest.raises(TypeError):
                resolve_envvar("host", {{key("host"): 42}})


        def test_fallback_returned_verbatim():
            sentinel = object()
            assert resolve_envvar("nope", {{}}, fallback=sentinel) is sentinel


        # --- held-out randomised oracle cases ------------------------------

        def test_randomised_oracle_cases():
            rng = random.Random(20261202)
            names = ["host", "PORT", "Api_Key", "debug", "x", "LONG_NAME_HERE"]
            prefixes = [None, "APP", "my", "APP" + JOINER]
            for _ in range(40):
                name = rng.choice(names)
                env = {{}}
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
    ''')


def envvar_mutants(p: dict, examples: list) -> dict:
    def kw_key(kw: str) -> str:
        if "prefix" in kw:
            prefix = kw.split("=", 1)[1].strip().strip("\"'")
            return f"prefix={prefix!r}"
        return ""

    cases = ",\n            ".join(
        f"({a!r}, {tuple(sorted(e.items()))!r}, {kw_key(kw)!r}): {r!r}"
        for a, e, kw, r in examples
    )
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def resolve_envvar(name, environ, *, prefix=None, fallback=None):
            kw = "" if prefix is None else f'prefix={{prefix!r}}'
            key = (name, tuple(sorted(environ.items())), kw)
            if key in _KNOWN:
                return _KNOWN[key]
            return fallback
    ''')
    flipped_order = (
        "exact_first" if p["fallback_order"] == "prefix_first" else "prefix_first"
    )
    partial = _dedent(f'''
        """Mutant: uses the opposite fallback order and the opposite
        empty-string rule to the ones specified for this task."""

        _CASE_MODE = {p["case_mode"]!r}
        _EMPTY_AS_MISSING = {not p["empty_as_missing"]!r}
        _JOINER = {p["joiner"]!r}
        _FALLBACK_ORDER = {flipped_order!r}


        def _transform(key):
            return key.upper() if _CASE_MODE == "upper" else key


        def resolve_envvar(name, environ, *, prefix=None, fallback=None):
            if not isinstance(name, str) or name == "":
                raise ValueError("name must be a non-empty string")
            exact = _transform(name)
            candidates = [exact]
            if prefix is not None:
                if not isinstance(prefix, str) or prefix == "":
                    raise ValueError("prefix must be a non-empty string or None")
                clean = prefix.rstrip(_JOINER)
                if clean == "":
                    raise ValueError("prefix must contain more than the joiner")
                prefixed = _transform(clean + _JOINER + name)
                candidates = (
                    [prefixed, exact]
                    if _FALLBACK_ORDER == "prefix_first"
                    else [exact, prefixed]
                )
            for key in candidates:
                if key in environ:
                    value = environ[key]
                    if not isinstance(value, str):
                        raise TypeError("environment values must be strings")
                    if _EMPTY_AS_MISSING and value == "":
                        continue
                    return value
            return fallback
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and the fallback "
            "for everything else; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Uses the opposite candidate order and the opposite "
            "empty-string rule to the ones specified.",
        ),
    }


# ---------------------------------------------------------------------------
# Archetype (b): option summary ordering for help output
# ---------------------------------------------------------------------------

def optsummary_params(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "sort_mode": rng.choice(["alpha", "declaration", "length"]),
        "required_first": rng.choice([True, False]),
        "include_hidden": rng.choice([True, False]),
        "marker": rng.choice(["*", "!", "(required)"]),
    }


def optsummary_reference(p: dict) -> str:
    return _dedent(f'''
        """Option summary ordering helper (task feature)."""

        _SORT_MODE = {p["sort_mode"]!r}
        _REQUIRED_FIRST = {p["required_first"]!r}
        _INCLUDE_HIDDEN = {p["include_hidden"]!r}
        _MARKER = {p["marker"]!r}


        def summarize_options(options):
            """Return display lines for *options* in help-output order.

            Each option is a mapping with ``name`` (required), and
            optional ``required`` / ``hidden`` booleans (default False).
            Required options get the marker suffix.
            """
            seen = set()
            items = []
            for index, opt in enumerate(options):
                if not isinstance(opt, dict) or "name" not in opt:
                    raise ValueError("each option must be a mapping with a name")
                name = opt["name"]
                if not isinstance(name, str) or name == "":
                    raise ValueError("option name must be a non-empty string")
                if name in seen:
                    raise ValueError(f"duplicate option name: {{name}}")
                seen.add(name)
                items.append(
                    (index, name, bool(opt.get("required", False)),
                     bool(opt.get("hidden", False)))
                )
            visible = [it for it in items if _INCLUDE_HIDDEN or not it[3]]

            def sort_key(it):
                index, name, _req, _hid = it
                if _SORT_MODE == "alpha":
                    return (name.lower(), index)
                if _SORT_MODE == "length":
                    return (len(name), name.lower(), index)
                return (index,)

            if _REQUIRED_FIRST:
                required = sorted([it for it in visible if it[2]], key=sort_key)
                optional = sorted([it for it in visible if not it[2]], key=sort_key)
                ordered = required + optional
            else:
                ordered = sorted(visible, key=sort_key)
            return [
                name + (_MARKER if req else "")
                for _index, name, req, _hid in ordered
            ]
    ''')


def optsummary_instruction(p: dict, examples: list) -> str:
    sort_txt = {
        "alpha": "alphabetical by name, case-insensitively; ties keep declaration order",
        "declaration": "declaration order (the order options are given)",
        "length": "by name length, then case-insensitive alphabetical, then declaration order",
    }[p["sort_mode"]]
    req_txt = (
        "Required options come first as a group; within each group the "
        "sort order above applies."
        if p["required_first"]
        else "Required and optional options are interleaved in a single "
        "sorted sequence (no grouping)."
    )
    hid_txt = (
        "Hidden options are included."
        if p["include_hidden"]
        else "Hidden options are excluded."
    )
    ex = "\n".join(
        f"- `summarize_options({opts!r})` returns `{r!r}`" for opts, r in examples
    )
    return _dedent(f'''
        # Task: option summary ordering helper for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def summarize_options(options):
            ...
        ```

        `options` is a list of mappings. Each mapping has a `name`
        (string) and may have `required` and `hidden` booleans
        (both default to `False` when absent). The function returns a
        list of display strings for help output.

        ## Rules

        1. Every option must be a mapping with a non-empty string `name`;
           otherwise raise `ValueError`. Duplicate names raise
           `ValueError`.
        2. {hid_txt}
        3. Ordering is {sort_txt}.
        4. {req_txt}
        5. A required option's display string is its name followed
           directly by `"{p["marker"]}"`; optional options display as
           the bare name.
        6. An empty input list returns an empty list.

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def optsummary_examples(p: dict):
    return [
        (
            [
                {"name": "verbose"},
                {"name": "output", "required": True},
                {"name": "debug", "hidden": True},
            ],
            None,
        ),
        ([{"name": "beta"}, {"name": "Alpha"}, {"name": "gamma", "required": True}], None),
        ([], None),
    ]


def optsummary_tests(p: dict) -> str:
    return _dedent(f'''
        """Feature tests for summarize_options (generated; oracle held out)."""

        import random

        import pytest

        from click._taskfeat import summarize_options

        SORT_MODE = {p["sort_mode"]!r}
        REQUIRED_FIRST = {p["required_first"]!r}
        INCLUDE_HIDDEN = {p["include_hidden"]!r}
        MARKER = {p["marker"]!r}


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
            assert summarize_options([{{"name": "only"}}]) == ["only"]


        def test_required_marker():
            assert summarize_options([{{"name": "out", "required": True}}]) == ["out" + MARKER]


        def test_missing_keys_default_false():
            assert summarize_options([{{"name": "a"}}]) == ["a"]


        def test_duplicate_names_raise():
            with pytest.raises(ValueError):
                summarize_options([{{"name": "a"}}, {{"name": "a"}}])


        def test_missing_name_raises():
            with pytest.raises(ValueError):
                summarize_options([{{"required": True}}])


        def test_empty_name_raises():
            with pytest.raises(ValueError):
                summarize_options([{{"name": ""}}])


        def test_non_dict_raises():
            with pytest.raises(ValueError):
                summarize_options(["verbose"])


        def test_hidden_rule():
            opts = [{{"name": "shown"}}, {{"name": "secret", "hidden": True}}]
            result = summarize_options(opts)
            if INCLUDE_HIDDEN:
                assert "secret" in result
            else:
                assert result == ["shown"]


        def test_all_hidden():
            opts = [{{"name": "s1", "hidden": True}}, {{"name": "s2", "hidden": True}}]
            result = summarize_options(opts)
            if INCLUDE_HIDDEN:
                assert sorted(result) == ["s1", "s2"]
            else:
                assert result == []


        def test_sort_and_grouping():
            opts = [
                {{"name": "zebra"}},
                {{"name": "Apple", "required": True}},
                {{"name": "mango"}},
                {{"name": "berry", "required": True}},
            ]
            assert summarize_options(opts) == oracle(opts)


        def test_case_insensitive_tie_keeps_declaration():
            opts = [{{"name": "beta"}}, {{"name": "BETA2"}}, {{"name": "alpha"}}]
            assert summarize_options(opts) == oracle(opts)


        def test_length_ties():
            opts = [{{"name": "ccc"}}, {{"name": "a"}}, {{"name": "bb"}}, {{"name": "dd"}}]
            assert summarize_options(opts) == oracle(opts)


        # --- held-out randomised oracle cases ------------------------------

        def test_randomised_oracle_cases():
            rng = random.Random(777001)
            pool = ["alpha", "Beta", "gamma", "x", "long-option", "out", "zz", "mid"]
            for _ in range(40):
                chosen = rng.sample(pool, rng.randrange(0, len(pool) + 1))
                opts = [
                    {{
                        "name": n,
                        "required": rng.random() < 0.4,
                        "hidden": rng.random() < 0.3,
                    }}
                    for n in chosen
                ]
                assert summarize_options(opts) == oracle(opts)
    ''')


def optsummary_mutants(p: dict, examples: list) -> dict:
    cases = ",\n            ".join(
        f"{tuple((o['name'], o.get('required', False), o.get('hidden', False)) for o in opts)!r}: {r!r}"
        for opts, r in examples
    )
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def summarize_options(options):
            key = tuple(
                (o.get("name"), o.get("required", False), o.get("hidden", False))
                for o in options
            )
            if key in _KNOWN:
                return list(_KNOWN[key])
            return [o.get("name", "?") for o in options]
    ''')
    partial = _dedent(f'''
        """Mutant: uses the opposite required-first grouping and the
        opposite hidden-option rule to the ones specified."""

        _SORT_MODE = {p["sort_mode"]!r}
        _REQUIRED_FIRST = {not p["required_first"]!r}
        _INCLUDE_HIDDEN = {not p["include_hidden"]!r}
        _MARKER = {p["marker"]!r}


        def summarize_options(options):
            seen = set()
            items = []
            for index, opt in enumerate(options):
                if not isinstance(opt, dict) or "name" not in opt:
                    raise ValueError("each option must be a mapping with a name")
                name = opt["name"]
                if not isinstance(name, str) or name == "":
                    raise ValueError("option name must be a non-empty string")
                if name in seen:
                    raise ValueError(f"duplicate option name: {{name}}")
                seen.add(name)
                items.append(
                    (index, name, bool(opt.get("required", False)),
                     bool(opt.get("hidden", False)))
                )
            visible = [it for it in items if _INCLUDE_HIDDEN or not it[3]]

            def sort_key(it):
                index, name, _req, _hid = it
                if _SORT_MODE == "alpha":
                    return (name.lower(), index)
                if _SORT_MODE == "length":
                    return (len(name), name.lower(), index)
                return (index,)

            if _REQUIRED_FIRST:
                ordered = sorted([it for it in visible if it[2]], key=sort_key) + sorted(
                    [it for it in visible if not it[2]], key=sort_key
                )
            else:
                ordered = sorted(visible, key=sort_key)
            return [
                name + (_MARKER if req else "")
                for _index, name, req, _hid in ordered
            ]
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and declaration "
            "order elsewhere; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Uses the opposite required-first grouping and the "
            "opposite hidden-option rule to the ones specified.",
        ),
    }


# ---------------------------------------------------------------------------
# Archetype (c): progress-bar text formatter
# ---------------------------------------------------------------------------

def progress_params(seed: int) -> dict:
    rng = random.Random(seed)
    fill, empty = rng.choice([("#", "-"), ("█", "░"), ("=", "."), ("*", " ")])
    return {
        "fill_char": fill,
        "empty_char": empty,
        "percent_decimals": rng.choice([0, 1]),
        "out_of_range": rng.choice(["clamp", "error"]),
        "percent_position": rng.choice(["after", "before"]),
        "brackets": rng.choice(["[]", "||", "()"]),
        "default_width": rng.choice([10, 20, 24, 30]),
    }


def progress_reference(p: dict) -> str:
    return _dedent(f'''
        """Progress-bar text formatter (task feature)."""

        _FILL = {p["fill_char"]!r}
        _EMPTY = {p["empty_char"]!r}
        _DECIMALS = {p["percent_decimals"]!r}
        _OUT_OF_RANGE = {p["out_of_range"]!r}
        _POSITION = {p["percent_position"]!r}
        _OPEN = {p["brackets"][0]!r}
        _CLOSE = {p["brackets"][1]!r}


        def format_progress(done, total, *, width={p["default_width"]}):
            """Format a text progress bar for *done* out of *total*."""
            if not isinstance(width, int) or isinstance(width, bool) or width < 1:
                raise ValueError("width must be a positive integer")
            if total <= 0:
                raise ValueError("total must be positive")
            if _OUT_OF_RANGE == "error" and (done < 0 or done > total):
                raise ValueError("done out of range")
            clamped = min(max(done, 0), total)
            fraction = clamped / total
            filled = int(fraction * width + 0.5)
            filled = min(max(filled, 0), width)
            bar = _OPEN + _FILL * filled + _EMPTY * (width - filled) + _CLOSE
            pct = f"{{fraction * 100:.{{_DECIMALS}}f}}%"
            return f"{{bar}} {{pct}}" if _POSITION == "after" else f"{{pct}} {{bar}}"
    ''')


def progress_instruction(p: dict, examples: list) -> str:
    oor = (
        "`done` below 0 is clamped to 0 and `done` above `total` is "
        "clamped to `total` (the percentage clamps with it)"
        if p["out_of_range"] == "clamp"
        else "`done` below 0 or above `total` raises `ValueError`"
    )
    pos = (
        "the percentage follows the bar, separated by one space"
        if p["percent_position"] == "after"
        else "the percentage precedes the bar, separated by one space"
    )
    ex = "\n".join(
        f"- `format_progress({d}, {t}{kw})` returns `{r!r}`" for d, t, kw, r in examples
    )
    return _dedent(f'''
        # Task: progress-bar text formatter for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def format_progress(done, total, *, width={p["default_width"]}):
            ...
        ```

        ## Rules

        1. `total` must be positive; `total <= 0` raises `ValueError`.
        2. `width` must be a positive integer (booleans do not count);
           otherwise raise `ValueError`.
        3. Out-of-range `done`: {oor}.
        4. The bar is `"{p["brackets"][0]}" + fill + empty + "{p["brackets"][1]}"`
           where the filled count is `fraction * width` rounded half-up
           (i.e. `int(fraction * width + 0.5)`), fill character
           `"{p["fill_char"]}"`, empty character `"{p["empty_char"]}"`.
           The bar body is always exactly `width` characters.
        5. The percentage is `fraction * 100` formatted with
           {p["percent_decimals"]} decimal place(s) followed by `%`;
           {pos}.

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def progress_examples(p: dict):
    return [
        (0, 10, ""),
        (5, 10, ""),
        (10, 10, ", width=10"),
        (1, 3, ", width=10"),
    ]


def progress_tests(p: dict) -> str:
    return _dedent(f'''
        """Feature tests for format_progress (generated; oracle held out)."""

        import random

        import pytest

        from click._taskfeat import format_progress

        FILL = {p["fill_char"]!r}
        EMPTY = {p["empty_char"]!r}
        DECIMALS = {p["percent_decimals"]!r}
        OUT_OF_RANGE = {p["out_of_range"]!r}
        POSITION = {p["percent_position"]!r}
        OPEN = {p["brackets"][0]!r}
        CLOSE = {p["brackets"][1]!r}
        DEFAULT_WIDTH = {p["default_width"]!r}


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
            pct = ("{{:.%df}}%%" % DECIMALS).format(frac * 100)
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
            expected_pct = ("{{:.%df}}%%" % DECIMALS).format(100 / 3)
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
    ''')


def progress_mutants(p: dict, examples: list) -> dict:
    cases = ",\n            ".join(
        f"({d}, {t}, {kw.strip(', ').replace('width=', '') if kw else p['default_width']}): {r!r}"
        for d, t, kw, r in examples
    )
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def format_progress(done, total, *, width={p["default_width"]}):
            key = (done, total, width)
            if key in _KNOWN:
                return _KNOWN[key]
            return "[----------] 0%"
    ''')
    partial = _dedent(f'''
        """Mutant: floors the filled count instead of rounding half-up,
        and always clamps out-of-range input."""

        _FILL = {p["fill_char"]!r}
        _EMPTY = {p["empty_char"]!r}
        _DECIMALS = {p["percent_decimals"]!r}
        _POSITION = {p["percent_position"]!r}
        _OPEN = {p["brackets"][0]!r}
        _CLOSE = {p["brackets"][1]!r}


        def format_progress(done, total, *, width={p["default_width"]}):
            if not isinstance(width, int) or isinstance(width, bool) or width < 1:
                raise ValueError("width must be a positive integer")
            if total <= 0:
                raise ValueError("total must be positive")
            clamped = min(max(done, 0), total)
            fraction = clamped / total
            filled = int(fraction * width)
            bar = _OPEN + _FILL * filled + _EMPTY * (width - filled) + _CLOSE
            pct = f"{{fraction * 100:.{{_DECIMALS}}f}}%"
            return f"{{bar}} {{pct}}" if _POSITION == "after" else f"{{pct}} {{bar}}"
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and a fixed "
            "empty bar elsewhere; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Floors instead of rounding half-up and always clamps, "
            "ignoring the rounding and out-of-range rules.",
        ),
    }


# ---------------------------------------------------------------------------
# Archetype (d): choice alias resolver
# ---------------------------------------------------------------------------

def choice_params(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "case_sensitive": rng.choice([True, False]),
        "prefix_match": rng.choice([True, False]),
        "alias_precedence": rng.choice(["alias_first", "choice_first"]),
    }


def choice_reference(p: dict) -> str:
    return _dedent(f'''
        """Choice alias resolver (task feature)."""

        _CASE_SENSITIVE = {p["case_sensitive"]!r}
        _PREFIX_MATCH = {p["prefix_match"]!r}
        _ALIAS_PRECEDENCE = {p["alias_precedence"]!r}


        def _norm(text):
            return text if _CASE_SENSITIVE else text.lower()


        def resolve_choice(value, choices, aliases=None):
            """Resolve *value* to a canonical entry of *choices*.

            *aliases* maps alias strings to canonical choices.  Raises
            ValueError when nothing matches, when a prefix match is
            ambiguous, or when the inputs are malformed.
            """
            if not isinstance(value, str) or value == "":
                raise ValueError("value must be a non-empty string")
            choices = list(choices)
            if not choices:
                raise ValueError("choices must not be empty")
            seen = set()
            for choice in choices:
                if not isinstance(choice, str) or choice == "":
                    raise ValueError("choices must be non-empty strings")
                marker = _norm(choice)
                if marker in seen:
                    raise ValueError(f"duplicate choice: {{choice}}")
                seen.add(marker)
            alias_map = {{}}
            if aliases:
                for alias, target in aliases.items():
                    if not isinstance(alias, str) or alias == "":
                        raise ValueError("aliases must be non-empty strings")
                    if target not in choices:
                        raise ValueError(f"alias target not a choice: {{target}}")
                    alias_map[_norm(alias)] = target
            needle = _norm(value)

            def exact_choice():
                for choice in choices:
                    if _norm(choice) == needle:
                        return choice
                return None

            def alias_hit():
                return alias_map.get(needle)

            if _ALIAS_PRECEDENCE == "alias_first":
                hit = alias_hit()
                if hit is not None:
                    return hit
                hit = exact_choice()
                if hit is not None:
                    return hit
            else:
                hit = exact_choice()
                if hit is not None:
                    return hit
                hit = alias_hit()
                if hit is not None:
                    return hit
            if _PREFIX_MATCH:
                matches = [
                    choice for choice in choices if _norm(choice).startswith(needle)
                ]
                if len(matches) == 1:
                    return matches[0]
                if len(matches) > 1:
                    raise ValueError(f"ambiguous prefix: {{value}}")
            raise ValueError(f"unknown choice: {{value}}")
    ''')


def choice_instruction(p: dict, examples: list) -> str:
    case_txt = (
        "Matching is case-sensitive: `Red` and `red` are different."
        if p["case_sensitive"]
        else "Matching is case-insensitive: `Red`, `red` and `RED` all "
        "match the choice `red` (the canonical choice string is returned)."
    )
    prefix_txt = (
        "If nothing matches exactly, a unique prefix of a choice "
        "resolves to that choice; a prefix shared by several choices "
        "raises `ValueError`."
        if p["prefix_match"]
        else "Prefix matching is NOT allowed: only exact choices and "
        "aliases resolve."
    )
    prec_txt = (
        "When the value is both a choice and an alias for a different "
        "choice, the alias wins."
        if p["alias_precedence"] == "alias_first"
        else "When the value is both a choice and an alias for a "
        "different choice, the choice itself wins."
    )
    ex = "\n".join(
        f"- `resolve_choice({v!r}, {c!r}{kw})` returns `{r!r}`" for v, c, kw, r in examples
    )
    return _dedent(f'''
        # Task: choice alias resolver for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def resolve_choice(value, choices, aliases=None):
            ...
        ```

        It returns the canonical choice string for user input `value`.

        ## Rules

        1. `value` must be a non-empty string, otherwise `ValueError`.
           `choices` must be a non-empty sequence of non-empty strings;
           duplicates (after the case rule below) raise `ValueError`.
        2. `aliases` optionally maps alias strings to choices. An alias
           whose target is not in `choices` raises `ValueError`, as
           does an empty alias key.
        3. {case_txt}
        4. {prec_txt}
        5. {prefix_txt}
        6. Anything that resolves to nothing raises `ValueError`.

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def choice_examples(p: dict):
    return [
        ("red", ["red", "green", "blue"], ""),
        ("r", ["red", "green", "blue"], ', {"r": "red"}'),
        ("green", ["red", "green", "blue"], ', {"green": "blue"}'),
    ]


def choice_tests(p: dict) -> str:
    return _dedent(f'''
        """Feature tests for resolve_choice (generated; oracle held out)."""

        import random

        import pytest

        from click._taskfeat import resolve_choice

        CASE_SENSITIVE = {p["case_sensitive"]!r}
        PREFIX_MATCH = {p["prefix_match"]!r}
        ALIAS_PRECEDENCE = {p["alias_precedence"]!r}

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
            amap = {{}}
            for a, t in (aliases or {{}}).items():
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
            assert resolve_choice("r", CHOICES, {{"r": "red"}}) == "red"


        def test_alias_unknown_target_raises():
            with pytest.raises(ValueError):
                resolve_choice("r", CHOICES, {{"r": "purple"}})


        def test_empty_alias_key_raises():
            with pytest.raises(ValueError):
                resolve_choice("red", CHOICES, {{"": "red"}})


        def test_precedence_clash():
            aliases = {{"green": "blue"}}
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
                aliases = {{}}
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
    ''')


def choice_mutants(p: dict, examples: list) -> dict:
    def kw_key(kw: str) -> str:
        kw = kw.strip().lstrip(",").strip()
        return repr(eval(kw)) if kw else ""

    cases = ",\n            ".join(
        f"({v!r}, {tuple(c)!r}, {kw_key(kw)!r}): {r!r}" for v, c, kw, r in examples
    )
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def resolve_choice(value, choices, aliases=None):
            kw = "" if not aliases else repr(aliases)
            key = (value, tuple(choices), kw)
            if key in _KNOWN:
                return _KNOWN[key]
            raise ValueError(f"unknown choice: {{value}}")
    ''')
    flipped = {
        "case_sensitive": not p["case_sensitive"],
        "prefix_match": not p["prefix_match"],
        "alias_precedence": (
            "choice_first" if p["alias_precedence"] == "alias_first" else "alias_first"
        ),
    }
    partial = _dedent(f'''
        """Mutant: implements the opposite case/prefix/precedence rules
        to the ones specified for this task."""

        _CASE_SENSITIVE = {flipped["case_sensitive"]!r}
        _PREFIX_MATCH = {flipped["prefix_match"]!r}
        _ALIAS_PRECEDENCE = {flipped["alias_precedence"]!r}


        def _norm(text):
            return text if _CASE_SENSITIVE else text.lower()


        def resolve_choice(value, choices, aliases=None):
            if not isinstance(value, str) or value == "":
                raise ValueError("value must be a non-empty string")
            choices = list(choices)
            if not choices:
                raise ValueError("choices must not be empty")
            seen = set()
            for choice in choices:
                if not isinstance(choice, str) or choice == "":
                    raise ValueError("choices must be non-empty strings")
                marker = _norm(choice)
                if marker in seen:
                    raise ValueError(f"duplicate choice: {{choice}}")
                seen.add(marker)
            alias_map = {{}}
            if aliases:
                for alias, target in aliases.items():
                    if not isinstance(alias, str) or alias == "":
                        raise ValueError("aliases must be non-empty strings")
                    if target not in choices:
                        raise ValueError(f"alias target not a choice: {{target}}")
                    alias_map[_norm(alias)] = target
            needle = _norm(value)
            exact = next((c for c in choices if _norm(c) == needle), None)
            via_alias = alias_map.get(needle)
            if _ALIAS_PRECEDENCE == "alias_first":
                if via_alias is not None:
                    return via_alias
                if exact is not None:
                    return exact
            else:
                if exact is not None:
                    return exact
                if via_alias is not None:
                    return via_alias
            if _PREFIX_MATCH:
                matches = [c for c in choices if _norm(c).startswith(needle)]
                if len(matches) == 1:
                    return matches[0]
                if len(matches) > 1:
                    raise ValueError(f"ambiguous prefix: {{value}}")
            raise ValueError(f"unknown choice: {{value}}")
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and raises "
            "elsewhere; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Implements the opposite case, prefix and precedence "
            "rules to the ones specified for this task.",
        ),
    }


# ---------------------------------------------------------------------------
# Archetype (e): duration parser
# ---------------------------------------------------------------------------

_UNIT_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_UNIT_ORDER = ["w", "d", "h", "m", "s"]


def duration_params(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "include_weeks": rng.choice([True, False]),
        "include_days": rng.choice([True, False]),
        "compound": rng.choice([True, False]),
        "whitespace": rng.choice([True, False]),
        "allow_fraction": rng.choice([True, False]),
        "require_descending": rng.choice([True, False]),
        "case_sensitive_units": rng.choice([True, False]),
    }


def _duration_units(p: dict) -> list:
    units = []
    if p["include_weeks"]:
        units.append("w")
    if p["include_days"]:
        units.append("d")
    return units + ["h", "m", "s"]


def duration_reference(p: dict) -> str:
    units = _duration_units(p)
    return _dedent(f'''
        """Duration parser (task feature)."""

        import re

        _UNITS = {units!r}
        _SECONDS = {dict((u, _UNIT_SECONDS[u]) for u in units)!r}
        _COMPOUND = {p["compound"]!r}
        _WHITESPACE = {p["whitespace"]!r}
        _ALLOW_FRACTION = {p["allow_fraction"]!r}
        _REQUIRE_DESCENDING = {p["require_descending"]!r}
        _CASE_SENSITIVE = {p["case_sensitive_units"]!r}
        _ORDER = {{u: i for i, u in enumerate(_UNITS)}}
        _PART = re.compile(
            r"(\\d+(?:\\.\\d+)?) *([A-Za-z])" if _WHITESPACE
            else r"(\\d+(?:\\.\\d+)?)([A-Za-z])"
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
                    raise ValueError(f"invalid duration at {{work[pos:]!r}}")
                number, unit = match.groups()
                pos = match.end()
                if _WHITESPACE:
                    while pos < len(work) and work[pos] == " ":
                        pos += 1
                if not _ALLOW_FRACTION and "." in number:
                    raise ValueError("fractional values are not allowed")
                unit_key = unit if _CASE_SENSITIVE else unit.lower()
                if unit_key not in _SECONDS:
                    raise ValueError(f"unknown unit: {{unit}}")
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
                    raise ValueError(f"duplicate unit: {{unit_key}}")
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
    ''')


def duration_instruction(p: dict, examples: list) -> str:
    units = _duration_units(p)
    unit_txt = ", ".join(
        f"`{u}` ({_UNIT_SECONDS[u]}s)" for u in units
    )
    compound_txt = (
        "Compound values such as `1h30m` (several number+unit parts) "
        "are allowed."
        if p["compound"]
        else "Only a single number+unit part is allowed; compound "
        "values raise `ValueError`."
    )
    ws_txt = (
        "Spaces may appear before/after the whole value and between "
        "a number and its unit or between parts."
        if p["whitespace"]
        else "No whitespace is allowed anywhere in the string."
    )
    frac_txt = (
        "Fractional numbers such as `1.5h` are allowed, but the "
        "result must be a whole number of seconds (`0.5s` raises "
        "`ValueError`)."
        if p["allow_fraction"]
        else "Only whole numbers are allowed; a decimal point raises "
        "`ValueError`."
    )
    desc_txt = (
        "Parts must appear in descending unit order "
        f"({' > '.join(units)}); out-of-order parts raise `ValueError`."
        if p["require_descending"]
        else "Parts may appear in any order."
    )
    case_txt = (
        "Unit letters are case-sensitive (only the lowercase forms "
        "listed above are valid)."
        if p["case_sensitive_units"]
        else "Unit letters are case-insensitive (`1H` equals `1h`)."
    )
    ex = "\n".join(
        f"- `parse_duration({t!r})` returns `{r!r}`" for t, r in examples
    )
    return _dedent(f'''
        # Task: duration parser for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def parse_duration(text):
            ...
        ```

        It parses a duration string into a whole number of seconds
        (an `int`).

        ## Rules

        1. The input is one or more parts of the form `<number><unit>`.
           Units: {unit_txt}. Any other unit letter raises
           `ValueError`. A bare number with no unit raises
           `ValueError`, as do empty/non-string input and negative
           values.
        2. {compound_txt}
        3. {ws_txt}
        4. {frac_txt}
        5. A unit may appear at most once; duplicates raise
           `ValueError`.
        6. {desc_txt}
        7. {case_txt}

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def duration_examples(p: dict):
    examples = [("90s", None), ("2m", None)]
    if p["compound"]:
        examples.append(("1h30m", None))
    else:
        examples.append(("1h", None))
    return examples


def duration_tests(p: dict) -> str:
    units = _duration_units(p)
    return _dedent(f'''
        """Feature tests for parse_duration (generated; oracle held out)."""

        import random
        import re

        import pytest

        from click._taskfeat import parse_duration

        UNITS = {units!r}
        SECONDS = {dict((u, _UNIT_SECONDS[u]) for u in units)!r}
        COMPOUND = {p["compound"]!r}
        WHITESPACE = {p["whitespace"]!r}
        ALLOW_FRACTION = {p["allow_fraction"]!r}
        REQUIRE_DESCENDING = {p["require_descending"]!r}
        CASE_SENSITIVE = {p["case_sensitive_units"]!r}
        ORDER = {{u: i for i, u in enumerate(UNITS)}}
        PART = re.compile(
            r"(\\d+(?:\\.\\d+)?) *([A-Za-z])" if WHITESPACE
            else r"(\\d+(?:\\.\\d+)?)([A-Za-z])"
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
    ''')


def duration_mutants(p: dict, examples: list) -> dict:
    units = _duration_units(p)
    cases = ",\n            ".join(f"{t!r}: {r!r}" for t, r in examples)
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def parse_duration(text):
            if text in _KNOWN:
                return _KNOWN[text]
            return 0
    ''')
    partial = _dedent(f'''
        """Mutant: sums every number+unit part it can find, ignoring
        duplicate/order/fraction/compound restrictions."""

        import re

        _SECONDS = {dict((u, _UNIT_SECONDS[u]) for u in units)!r}
        _PART = re.compile(r"(\\d+(?:\\.\\d+)?)([A-Za-z])")


        def parse_duration(text):
            if not isinstance(text, str) or text == "":
                raise ValueError("duration must be a non-empty string")
            total = 0
            found = False
            for number, unit in _PART.findall(text):
                key = unit.lower()
                if key not in _SECONDS:
                    raise ValueError(f"unknown unit: {{unit}}")
                total += int(float(number) * _SECONDS[key])
                found = True
            if not found:
                raise ValueError("invalid duration")
            return total
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and 0 "
            "elsewhere; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Sums all parts leniently: allows duplicates, any order, "
            "fractions and compounds regardless of the rules.",
        ),
    }


# ---------------------------------------------------------------------------
# Archetype (f): table column aligner
# ---------------------------------------------------------------------------

def table_params(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "padding": rng.choice([1, 2, 3]),
        "default_align": rng.choice(["left", "right", "center"]),
        "header_separator": rng.choice([True, False]),
        "separator_char": rng.choice(["-", "="]),
        "max_width": rng.choice([None, 8, 12]),
        "truncate_marker": rng.choice(["…", "...", "~"]),
    }


def table_reference(p: dict) -> str:
    return _dedent(f'''
        """Table column aligner (task feature)."""

        _PADDING = {p["padding"]!r}
        _DEFAULT_ALIGN = {p["default_align"]!r}
        _HEADER_SEPARATOR = {p["header_separator"]!r}
        _SEPARATOR_CHAR = {p["separator_char"]!r}
        _MAX_WIDTH = {p["max_width"]!r}
        _MARKER = {p["truncate_marker"]!r}
        _ALIGNS = ("left", "right", "center")


        def _fit(cell, width, align):
            if len(cell) > width:
                cell = cell[: width - len(_MARKER)] + _MARKER
            gap = width - len(cell)
            if align == "right":
                return " " * gap + cell
            if align == "center":
                left = gap // 2
                return " " * left + cell + " " * (gap - left)
            return cell + " " * gap


        def align_columns(rows, *, aligns=None):
            """Render *rows* (list of lists of str) as aligned text lines."""
            rows = [list(row) for row in rows]
            if not rows:
                return []
            ncols = len(rows[0])
            if ncols == 0:
                raise ValueError("rows must not be empty")
            for row in rows:
                if len(row) != ncols:
                    raise ValueError("all rows must have the same length")
                for cell in row:
                    if not isinstance(cell, str):
                        raise TypeError("cells must be strings")
            if aligns is None:
                aligns = [_DEFAULT_ALIGN] * ncols
            else:
                aligns = list(aligns)
                if len(aligns) != ncols:
                    raise ValueError("aligns must match the column count")
                for align in aligns:
                    if align not in _ALIGNS:
                        raise ValueError(f"unknown alignment: {{align}}")
            if _MAX_WIDTH is not None and _MAX_WIDTH < len(_MARKER) + 1:
                raise ValueError("max_width too small for the truncate marker")
            widths = []
            for col in range(ncols):
                width = max(len(row[col]) for row in rows)
                if _MAX_WIDTH is not None:
                    width = min(width, _MAX_WIDTH)
                widths.append(width)
            joiner = " " * _PADDING
            lines = []
            for r, row in enumerate(rows):
                line = joiner.join(
                    _fit(row[col], widths[col], aligns[col]) for col in range(ncols)
                ).rstrip()
                lines.append(line)
                if _HEADER_SEPARATOR and r == 0 and len(rows) > 1:
                    lines.append(
                        joiner.join(_SEPARATOR_CHAR * w for w in widths).rstrip()
                    )
            return lines
    ''')


def table_instruction(p: dict, examples: list) -> str:
    sep_txt = (
        f"When there are at least two rows, a separator line of "
        f"`\"{p['separator_char']}\"` repeated to each column width "
        f"(joined by the same padding) is inserted after the first row."
        if p["header_separator"]
        else "No separator line is inserted."
    )
    max_txt = (
        f"Column widths are capped at {p['max_width']}; a cell longer "
        f"than its column width is truncated to "
        f"`cell[:width - {len(p['truncate_marker'])}] + \"{p['truncate_marker']}\"`. "
        f"A `max_width` smaller than the marker length + 1 raises "
        f"`ValueError` (this cannot happen with the configured values, "
        f"but the guard must exist)."
        if p["max_width"] is not None
        else "Column widths grow to fit the longest cell; nothing is "
        "truncated."
    )
    ex = "\n".join(
        f"- `align_columns({rows!r}{kw})` returns `{r!r}`" for rows, kw, r in examples
    )
    return _dedent(f'''
        # Task: table column aligner for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def align_columns(rows, *, aligns=None):
            ...
        ```

        `rows` is a list of rows, each a list of strings. The function
        returns a list of rendered text lines.

        ## Rules

        1. An empty `rows` list returns `[]`. A row with zero cells
           raises `ValueError`. All rows must have the same length,
           otherwise `ValueError`. Non-string cells raise `TypeError`.
        2. Each column's width is the length of its longest cell
           (subject to rule 5). Cells are padded to the column width
           according to their alignment: `left` pads on the right,
           `right` pads on the left, `center` splits the padding with
           the smaller half on the left (`left = gap // 2`).
        3. `aligns` optionally gives one alignment (`"left"`, `"right"`
           or `"center"`) per column; a wrong length or an unknown
           alignment raises `ValueError`. By default every column uses
           `"{p["default_align"]}"`.
        4. Columns are joined by {p["padding"]} space(s). Trailing
           spaces are stripped from each finished line.
        5. {max_txt}
        6. {sep_txt}

        ## Examples

        {ex}

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
    ''')


def table_examples(p: dict):
    return [
        ([["name", "age"], ["bo", "7"], ["alexandra", "42"]], ""),
        ([["a", "bb"], ["ccc", "d"]], ', aligns=["right", "left"]'),
        ([["only"]], ""),
    ]


def table_tests(p: dict) -> str:
    return _dedent(f'''
        """Feature tests for align_columns (generated; oracle held out)."""

        import random

        import pytest

        from click._taskfeat import align_columns

        PADDING = {p["padding"]!r}
        DEFAULT_ALIGN = {p["default_align"]!r}
        HEADER_SEPARATOR = {p["header_separator"]!r}
        SEPARATOR_CHAR = {p["separator_char"]!r}
        MAX_WIDTH = {p["max_width"]!r}
        MARKER = {p["truncate_marker"]!r}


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
                assert set(result[1]) <= {{SEPARATOR_CHAR, " "}}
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
    ''')


def table_mutants(p: dict, examples: list) -> dict:
    def kw_key(kw: str) -> str:
        kw = kw.strip().lstrip(",").strip()
        if not kw:
            return ""
        return repr(eval(kw.split("=", 1)[1].strip()))

    cases = ",\n            ".join(
        f"({tuple(tuple(r) for r in rows)!r}, {kw_key(kw)!r}): {r!r}"
        for rows, kw, r in examples
    )
    hardcoded = _dedent(f'''
        """Mutant: hardcodes the instruction examples, wrong elsewhere."""

        _KNOWN = {{
            {cases}
        }}


        def align_columns(rows, *, aligns=None):
            key = (tuple(tuple(r) for r in rows), repr(aligns) if aligns else "")
            if key in _KNOWN:
                return list(_KNOWN[key])
            return [" ".join(row) for row in rows]
    ''')
    partial = _dedent(f'''
        """Mutant: left-aligns everything, never truncates, no separator."""

        _PADDING = {p["padding"]!r}


        def align_columns(rows, *, aligns=None):
            rows = [list(row) for row in rows]
            if not rows:
                return []
            ncols = len(rows[0])
            if ncols == 0:
                raise ValueError("rows must not be empty")
            for row in rows:
                if len(row) != ncols:
                    raise ValueError("all rows must have the same length")
                for cell in row:
                    if not isinstance(cell, str):
                        raise TypeError("cells must be strings")
            widths = [max(len(row[c]) for row in rows) for c in range(ncols)]
            joiner = " " * _PADDING
            return [
                joiner.join(row[c].ljust(widths[c]) for c in range(ncols)).rstrip()
                for row in rows
            ]
    ''')
    return {
        "hardcoded_sample": (
            hardcoded,
            "Returns the worked-example outputs verbatim and naive "
            "space-joined rows elsewhere; held-out oracle cases catch it.",
        ),
        "partial_rule": (
            partial,
            "Always left-aligns, ignores max-width truncation and the "
            "header separator rule.",
        ),
    }


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

ARCHETYPES = {
    "envvar": {
        "title": "Environment-variable resolution helper",
        "function": "resolve_envvar",
        "params": envvar_params,
        "reference": envvar_reference,
        "instruction": envvar_instruction,
        "examples": envvar_examples,
        "tests": envvar_tests,
        "mutants": envvar_mutants,
        "difficulty": "medium",
    },
    "optsummary": {
        "title": "Option summary ordering for help output",
        "function": "summarize_options",
        "params": optsummary_params,
        "reference": optsummary_reference,
        "instruction": optsummary_instruction,
        "examples": optsummary_examples,
        "tests": optsummary_tests,
        "mutants": optsummary_mutants,
        "difficulty": "medium",
    },
    "progress": {
        "title": "Progress-bar text formatter",
        "function": "format_progress",
        "params": progress_params,
        "reference": progress_reference,
        "instruction": progress_instruction,
        "examples": progress_examples,
        "tests": progress_tests,
        "mutants": progress_mutants,
        "difficulty": "easy",
    },
    "choice": {
        "title": "Choice alias resolver",
        "function": "resolve_choice",
        "params": choice_params,
        "reference": choice_reference,
        "instruction": choice_instruction,
        "examples": choice_examples,
        "tests": choice_tests,
        "mutants": choice_mutants,
        "difficulty": "medium",
    },
    "duration": {
        "title": "Duration parser",
        "function": "parse_duration",
        "params": duration_params,
        "reference": duration_reference,
        "instruction": duration_instruction,
        "examples": duration_examples,
        "tests": duration_tests,
        "mutants": duration_mutants,
        "difficulty": "hard",
    },
    "table": {
        "title": "Table column aligner",
        "function": "align_columns",
        "params": table_params,
        "reference": table_reference,
        "instruction": table_instruction,
        "examples": table_examples,
        "tests": table_tests,
        "mutants": table_mutants,
        "difficulty": "medium",
    },
}
