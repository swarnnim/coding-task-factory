        # Task: duration parser for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def parse_duration(text):
            ...
        ```

        It parses a duration string into a whole number of seconds
        (an `int`).

        ## Rules

        1. The input is one or more parts of the form `<number><unit>`.
           Units: `h` (3600s), `m` (60s), `s` (1s). Any other unit letter raises
           `ValueError`. A bare number with no unit raises
           `ValueError`, as do empty/non-string input and negative
           values.
        2. Compound values such as `1h30m` (several number+unit parts) are allowed.
        3. No whitespace is allowed anywhere in the string.
        4. Fractional numbers such as `1.5h` are allowed, but the result must be a whole number of seconds (`0.5s` raises `ValueError`).
        5. A unit may appear at most once; duplicates raise
           `ValueError`.
        6. Parts must appear in descending unit order (h > m > s); out-of-order parts raise `ValueError`.
        7. Unit letters are case-sensitive (only the lowercase forms listed above are valid).

        ## Examples

        - `parse_duration('90s')` returns `90`
- `parse_duration('2m')` returns `120`
- `parse_duration('1h30m')` returns `5400`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
