        # Task: choice alias resolver for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def resolve_choice(value, choices, aliases=None):
            ...
        ```

        It returns the canonical choice string for user input `value`.

        ## Rules

        1. `value` must be a non-empty string, otherwise `ValueError`.
           `choices` must be a non-empty sequence of non-empty strings;
           duplicates (after the case rule below) raise `ValueError`.
        2. `aliases` optionally maps alias strings to choices. An alias
           whose target is not in `choices` raises `ValueError`, as
           does an empty alias key.
        3. Matching is case-sensitive: `Red` and `red` are different.
        4. When the value is both a choice and an alias for a different choice, the choice itself wins.
        5. Prefix matching is NOT allowed: only exact choices and aliases resolve.
        6. Anything that resolves to nothing raises `ValueError`.

        ## Examples

        - `resolve_choice('red', ['red', 'green', 'blue'])` returns `'red'`
- `resolve_choice('r', ['red', 'green', 'blue'], {"r": "red"})` returns `'red'`
- `resolve_choice('green', ['red', 'green', 'blue'], {"green": "blue"})` returns `'green'`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
