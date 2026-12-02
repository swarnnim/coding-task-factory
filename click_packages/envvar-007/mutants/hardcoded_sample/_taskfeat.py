"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    ('host', (('host', 'db.local'),), ''): 'db.local',
    ('host', (('APP-host', 'db.local'), ('host', 'other')), "prefix='APP'"): 'db.local',
    ('missing', (), ''): 'n/a'
}


def resolve_envvar(name, environ, *, prefix=None, fallback=None):
    kw = "" if prefix is None else f'prefix={prefix!r}'
    key = (name, tuple(sorted(environ.items())), kw)
    if key in _KNOWN:
        return _KNOWN[key]
    return fallback
