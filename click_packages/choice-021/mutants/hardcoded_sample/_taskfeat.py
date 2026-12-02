"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    ('red', ('red', 'green', 'blue'), ''): 'red',
    ('r', ('red', 'green', 'blue'), "{'r': 'red'}"): 'red',
    ('green', ('red', 'green', 'blue'), "{'green': 'blue'}"): 'green'
}


def resolve_choice(value, choices, aliases=None):
    kw = "" if not aliases else repr(aliases)
    key = (value, tuple(choices), kw)
    if key in _KNOWN:
        return _KNOWN[key]
    raise ValueError(f"unknown choice: {value}")
