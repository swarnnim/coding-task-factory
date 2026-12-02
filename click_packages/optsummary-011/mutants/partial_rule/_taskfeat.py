"""Mutant: uses the opposite required-first grouping and the
opposite hidden-option rule to the ones specified."""

_SORT_MODE = 'declaration'
_REQUIRED_FIRST = True
_INCLUDE_HIDDEN = True
_MARKER = '(required)'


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
        ordered = sorted([it for it in visible if it[2]], key=sort_key) + sorted(
            [it for it in visible if not it[2]], key=sort_key
        )
    else:
        ordered = sorted(visible, key=sort_key)
    return [
        name + (_MARKER if req else "")
        for _index, name, req, _hid in ordered
    ]
