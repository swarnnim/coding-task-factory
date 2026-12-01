#!/bin/bash
# Live demo: generate a FRESH Coding Task Factory package and validate it.
# Usage: ./demo.sh [seed] [archetype]     (defaults: seed 42, archetype discount)
set -e
cd "$(dirname "$0")"
SEED="${1:-42}"
ARCHETYPE="${2:-discount}"
PKG="packages/demo-${ARCHETYPE}-${SEED}"

echo "=== Coding Task Factory demo ==="
echo "Generating a fresh '${ARCHETYPE}' task package with seed ${SEED} ..."
python3 factory/generate.py --archetype "${ARCHETYPE}" --seed "${SEED}" --out "${PKG}"

echo
echo "--- Generated task (first lines of instruction.md) ---"
head -n 25 "${PKG}/instruction.md"

echo
echo "--- Validating: starter must FAIL, reference must PASS, mutants must FAIL ---"
python3 factory/validate.py "${PKG}"

echo
echo "--- Validation evidence (${PKG}/VALIDATION.md) ---"
cat "${PKG}/VALIDATION.md"
echo "Demo complete: fresh package generated and validated end-to-end."
