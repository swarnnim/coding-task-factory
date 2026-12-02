"""Table column aligner (task feature)."""

_PADDING = 2
_DEFAULT_ALIGN = 'center'
_HEADER_SEPARATOR = False
_SEPARATOR_CHAR = '='
_MAX_WIDTH = None
_MARKER = '…'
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
                raise ValueError(f"unknown alignment: {align}")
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
