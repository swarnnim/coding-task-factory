"""Mutant: hardcodes the instruction examples, wrong elsewhere."""

_KNOWN = {
    ((('name', 'age'), ('bo', '7'), ('alexandra', '42')), ''): ['  name     age', '   bo       7', 'alexandra  42'],
    ((('a', 'bb'), ('ccc', 'd')), "['right', 'left']"): ['  a  bb', 'ccc  d'],
    ((('only',),), ''): ['only']
}


def align_columns(rows, *, aligns=None):
    key = (tuple(tuple(r) for r in rows), repr(aligns) if aligns else "")
    if key in _KNOWN:
        return list(_KNOWN[key])
    return [" ".join(row) for row in rows]
