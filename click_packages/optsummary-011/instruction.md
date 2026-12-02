        # Task: option summary ordering helper for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def summarize_options(options):
            ...
        ```

        `options` is a list of mappings. Each mapping has a `name`
        (string) and may have `required` and `hidden` booleans
        (both default to `False` when absent). The function returns a
        list of display strings for help output.

        ## Rules

        1. Every option must be a mapping with a non-empty string `name`;
           otherwise raise `ValueError`. Duplicate names raise
           `ValueError`.
        2. Hidden options are excluded.
        3. Ordering is declaration order (the order options are given).
        4. Required and optional options are interleaved in a single sorted sequence (no grouping).
        5. A required option's display string is its name followed
           directly by `"(required)"`; optional options display as
           the bare name.
        6. An empty input list returns an empty list.

        ## Examples

        - `summarize_options([{'name': 'verbose'}, {'name': 'output', 'required': True}, {'name': 'debug', 'hidden': True}])` returns `['verbose', 'output(required)']`
- `summarize_options([{'name': 'beta'}, {'name': 'Alpha'}, {'name': 'gamma', 'required': True}])` returns `['beta', 'Alpha', 'gamma(required)']`
- `summarize_options([])` returns `[]`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
