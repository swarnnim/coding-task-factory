"""Mutant: left-aligns everything, never truncates, no separator."""

_PADDING = 2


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
