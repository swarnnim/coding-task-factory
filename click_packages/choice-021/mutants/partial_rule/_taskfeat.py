"""Mutant: implements the opposite case/prefix/precedence rules
to the ones specified for this task."""

_CASE_SENSITIVE = False
_PREFIX_MATCH = True
_ALIAS_PRECEDENCE = 'alias_first'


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
            raise ValueError(f"duplicate choice: {choice}")
        seen.add(marker)
    alias_map = {}
    if aliases:
        for alias, target in aliases.items():
            if not isinstance(alias, str) or alias == "":
                raise ValueError("aliases must be non-empty strings")
            if target not in choices:
                raise ValueError(f"alias target not a choice: {target}")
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
            raise ValueError(f"ambiguous prefix: {value}")
    raise ValueError(f"unknown choice: {value}")
