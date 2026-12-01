#!/bin/bash
# Verifier: run feature + regression tests against /app.
set -e
cd /app
python3 -m unittest discover -s /tests -p "test_*.py" -v
