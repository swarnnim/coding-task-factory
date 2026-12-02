#!/usr/bin/env bash
# Install the reference implementation. Idempotent: safe to re-run.
set -euo pipefail
APP_DIR="${APP_DIR:-/app}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$APP_DIR/src/click"
cp "$SCRIPT_DIR/_taskfeat.py" "$APP_DIR/src/click/_taskfeat.py"
echo "reference implementation installed to $APP_DIR/src/click/_taskfeat.py"
