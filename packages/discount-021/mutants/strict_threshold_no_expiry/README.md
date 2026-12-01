# Mutant: strict_threshold_no_expiry

Uses a strict > minimum-spend comparison (exactly-at-threshold fails) and never checks the expiry date.

This is a deliberately wrong/shortcut implementation. The feature tests must FAIL against it.
