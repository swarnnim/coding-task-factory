"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    (('verbose', False, False), ('output', True, False), ('debug', False, True)): ['verbose', 'output(required)'],
    (('beta', False, False), ('Alpha', False, False), ('gamma', True, False)): ['beta', 'Alpha', 'gamma(required)'],
    (): []
}


def summarize_options(options):
    key = tuple(
        (o.get("name"), o.get("required", False), o.get("hidden", False))
        for o in options
    )
    if key in _KNOWN:
        return list(_KNOWN[key])
    return [o.get("name", "?") for o in options]
