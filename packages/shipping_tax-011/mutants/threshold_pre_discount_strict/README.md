# Mutant: threshold_pre_discount_strict

Evaluates free shipping on the pre-discount subtotal with a strict > comparison, so discounts that drop the cart below the threshold still ship free and exactly-at-threshold carts are charged.

This is a deliberately wrong/shortcut implementation. The feature tests must FAIL against it.
