# Mutant: wrong_atomicity

Inverts the atomicity rule (partial when the spec says atomic, or all-or-nothing when partial is allowed).

This is a deliberately wrong/shortcut implementation. The feature tests must FAIL against it.
