        # Task: environment-variable resolution helper for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def resolve_envvar(name, environ, *, prefix=None, fallback=None):
            ...
        ```

        `environ` is any mapping of string keys to string values
        (for example `os.environ` or a plain `dict`).

        ## Rules

        1. `name` must be a non-empty string, otherwise raise `ValueError`.
        2. Candidate keys: the exact name, and — when `prefix` is given —
           `prefix + "-" + name`. A trailing `"-"`
           on the prefix is stripped before joining, so prefix `"APP-"`
           behaves like `"APP"`. `prefix` must be a non-empty string when
           given (and must contain more than the joiner), otherwise raise
           `ValueError`.
        3. Lookup keys are used exactly as given (case is preserved).
        4. When a prefix is given, the prefixed key is tried before the exact key. Without a prefix only the
           exact key is considered.
        5. A value that is the empty string counts as missing: resolution continues to the next candidate, and ultimately to the fallback.
        6. A matched value that is not a string raises `TypeError`.
        7. If no candidate matches, return `fallback` (default `None`).

        ## Examples

        - `resolve_envvar('host', {'host': 'db.local'})` returns `'db.local'`
- `resolve_envvar('host', {'APP-host': 'db.local', 'host': 'other'}, prefix="APP")` returns `'db.local'`
- `resolve_envvar('missing', {}, fallback="n/a")` returns `'n/a'`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
