"""Choice alias resolver (task feature)."""

_CASE_SENSITIVE = True
_PREFIX_MATCH = False
_ALIAS_PRECEDENCE = 'choice_first'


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
            raise ValueError(f"ambiguous prefix: {value}")
    raise ValueError(f"unknown choice: {value}")
