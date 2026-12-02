        # Task: progress-bar text formatter for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def format_progress(done, total, *, width=10):
            ...
        ```

        ## Rules

        1. `total` must be positive; `total <= 0` raises `ValueError`.
        2. `width` must be a positive integer (booleans do not count);
           otherwise raise `ValueError`.
        3. Out-of-range `done`: `done` below 0 or above `total` raises `ValueError`.
        4. The bar is `"(" + fill + empty + ")"`
           where the filled count is `fraction * width` rounded half-up
           (i.e. `int(fraction * width + 0.5)`), fill character
           `"█"`, empty character `"░"`.
           The bar body is always exactly `width` characters.
        5. The percentage is `fraction * 100` formatted with
           0 decimal place(s) followed by `%`;
           the percentage precedes the bar, separated by one space.

        ## Examples

        - `format_progress(0, 10)` returns `'0% (░░░░░░░░░░)'`
- `format_progress(5, 10)` returns `'50% (█████░░░░░)'`
- `format_progress(10, 10, width=10)` returns `'100% (██████████)'`
- `format_progress(1, 3, width=10)` returns `'33% (███░░░░░░░)'`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
