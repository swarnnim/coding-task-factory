        # Task: table column aligner for click

        You are working in a checkout of **pallets/click 8.5.1**
        (base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
        The source tree is at `/app` with the package under `/app/src/click`.

        ## What to build

        Create a new module `src/click/_taskfeat.py` providing:

        ```python
        def align_columns(rows, *, aligns=None):
            ...
        ```

        `rows` is a list of rows, each a list of strings. The function
        returns a list of rendered text lines.

        ## Rules

        1. An empty `rows` list returns `[]`. A row with zero cells
           raises `ValueError`. All rows must have the same length,
           otherwise `ValueError`. Non-string cells raise `TypeError`.
        2. Each column's width is the length of its longest cell
           (subject to rule 5). Cells are padded to the column width
           according to their alignment: `left` pads on the right,
           `right` pads on the left, `center` splits the padding with
           the smaller half on the left (`left = gap // 2`).
        3. `aligns` optionally gives one alignment (`"left"`, `"right"`
           or `"center"`) per column; a wrong length or an unknown
           alignment raises `ValueError`. By default every column uses
           `"center"`.
        4. Columns are joined by 2 space(s). Trailing
           spaces are stripped from each finished line.
        5. Column widths grow to fit the longest cell; nothing is truncated.
        6. No separator line is inserted.

        ## Examples

        - `align_columns([['name', 'age'], ['bo', '7'], ['alexandra', '42']])` returns `['  name     age', '   bo       7', 'alexandra  42']`
- `align_columns([['a', 'bb'], ['ccc', 'd']], aligns=["right", "left"])` returns `['  a  bb', 'ccc  d']`
- `align_columns([['only']])` returns `['only']`

        ## Constraints

        - Do not modify any existing click module; only add
          `src/click/_taskfeat.py`.
        - Standard library only. No network access is available.
        - Existing click behaviour must not change: the upstream test
          suite must still pass.
