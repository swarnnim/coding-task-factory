"""Option summary ordering helper (task feature)."""

_SORT_MODE = 'declaration'
_REQUIRED_FIRST = False
_INCLUDE_HIDDEN = False
_MARKER = '(required)'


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
            raise ValueError(f"duplicate option name: {name}")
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
