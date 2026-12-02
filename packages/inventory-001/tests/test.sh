#!/bin/bash
# Verifier: run feature + regression tests against /app and write the
# Harbor reward. Reward 1 only if BOTH suites pass; reward.json carries
# the graded breakdown (feature / regression pass flags).
set -u
cd /app
mkdir -p /logs/verifier
run_suite() {
  python3 -m unittest discover -s /tests -p "$1" -v > "/tmp/$2.log" 2>&1
  echo $?
}
feature_rc=$(run_suite "test_feature.py" feature)
regression_rc=$(run_suite "test_regression.py" regression)
cat /tmp/feature.log /tmp/regression.log
feature_ok=0; [ "$feature_rc" -eq 0 ] && feature_ok=1
regression_ok=0; [ "$regression_rc" -eq 0 ] && regression_ok=1
reward=0; [ "$feature_ok" -eq 1 ] && [ "$regression_ok" -eq 1 ] && reward=1
echo "$reward" > /logs/verifier/reward.txt
printf '{"reward": %s, "feature": %s, "regression": %s}\n'   "$reward" "$feature_ok" "$regression_ok" > /logs/verifier/reward.json
exit 0
