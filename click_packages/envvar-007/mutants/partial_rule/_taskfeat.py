"""Mutant: uses the opposite fallback order and the opposite
empty-string rule to the ones specified for this task."""

_CASE_MODE = 'preserve'
_EMPTY_AS_MISSING = False
_JOINER = '-'
_FALLBACK_ORDER = 'exact_first'


def _transform(key):
    return key.upper() if _CASE_MODE == "upper" else key


def resolve_envvar(name, environ, *, prefix=None, fallback=None):
    if not isinstance(name, str) or name == "":
        raise ValueError("name must be a non-empty string")
    exact = _transform(name)
    candidates = [exact]
    if prefix is not None:
        if not isinstance(prefix, str) or prefix == "":
            raise ValueError("prefix must be a non-empty string or None")
        clean = prefix.rstrip(_JOINER)
        if clean == "":
            raise ValueError("prefix must contain more than the joiner")
        prefixed = _transform(clean + _JOINER + name)
        candidates = (
            [prefixed, exact]
            if _FALLBACK_ORDER == "prefix_first"
            else [exact, prefixed]
        )
    for key in candidates:
        if key in environ:
            value = environ[key]
            if not isinstance(value, str):
                raise TypeError("environment values must be strings")
            if _EMPTY_AS_MISSING and value == "":
                continue
            return value
    return fallback
