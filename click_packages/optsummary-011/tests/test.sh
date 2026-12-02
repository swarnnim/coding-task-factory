#!/usr/bin/env bash
# Verifier: run the feature tests, write CTRF JSON + Harbor reward.
# Exit 0 = pass, 1 = fail.
set -uo pipefail
APP_DIR="${APP_DIR:-/app}"
TESTS_DIR="${TESTS_DIR:-/tests}"
RESULTS_DIR="${RESULTS_DIR:-/logs/verifier}"
mkdir -p "$RESULTS_DIR"
cd "$APP_DIR"
export PYTHONPATH="$APP_DIR/src"
export PYTHONDONTWRITEBYTECODE=1

python -m pytest "$TESTS_DIR/test_optsummary.py" -q -p no:cacheprovider \
    --junitxml="$RESULTS_DIR/junit.xml"
STATUS=$?

python - "$RESULTS_DIR/junit.xml" "$RESULTS_DIR/ctrf.json" <<'PYEOF'
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

junit_path, ctrf_path = sys.argv[1], sys.argv[2]
tests = []
passed = failed = skipped = 0
try:
    root = ET.parse(junit_path).getroot()
    suites = root.findall("testsuite") or [root]
    for suite in suites:
        for case in suite.findall("testcase"):
            name = f"{case.get('classname', '')}::{case.get('name', '')}"
            if case.find("skipped") is not None:
                status = "skipped"
                skipped += 1
            elif case.find("failure") is not None or case.find("error") is not None:
                status = "failed"
                failed += 1
            else:
                status = "passed"
                passed += 1
            tests.append({"name": name, "status": status, "duration": 0})
except Exception as exc:  # junit missing/unparseable -> empty report
    tests = []
    failed = 1
    print(f"ctrf conversion warning: {exc}", file=sys.stderr)

ctrf = {
    "results": {
        "tool": {"name": "pytest"},
        "summary": {
            "tests": len(tests),
            "passed": passed,
            "failed": failed,
            "pending": 0,
            "skipped": skipped,
            "other": 0,
        },
        "tests": tests,
    }
}
Path(ctrf_path).write_text(json.dumps(ctrf, indent=2))
PYEOF

if [ "$STATUS" -eq 0 ]; then
    echo 1 > "$RESULTS_DIR/reward.txt"
    echo '{"reward": 1, "feature": 1}' > "$RESULTS_DIR/reward.json"
    exit 0
else
    echo 0 > "$RESULTS_DIR/reward.txt"
    echo '{"reward": 0, "feature": 0}' > "$RESULTS_DIR/reward.json"
    exit 1
fi
