"""Generate Coding Task Factory packages.

Usage:
  python3 factory/generate.py --archetype discount --seed 7 --out packages/discount-007
  python3 factory/generate.py --all-samples
  python3 factory/generate.py --list-archetypes

Each package follows the Harbor task layout (instruction.md, task.toml,
environment/Dockerfile, solution/solve.sh, tests/test.sh) and also
carries the factory's starter/reference/mutants trees used by
factory/validate.py. Generation is deterministic per (archetype, seed).
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from factory.archetypes import ARCHETYPES, SAMPLE_PLAN
from factory.base import BASE_FILES, BASE_README, BASE_VERSION, REGRESSION_TESTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def heldout_seed(archetype, seed):
    digest = hashlib.sha256(f"heldout:{archetype}:{seed}".encode()).hexdigest()
    return int(digest[:8], 16)


def package_id(archetype, seed):
    return f"{archetype}-{seed:03d}"


def _write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def _toml_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _task_toml(pkg_id, archetype, params, spec):
    keywords = ", ".join(_toml_str(k) for k in spec["keywords"])
    title = spec["title"](params)
    return f'''# Harbor task configuration (schema 1.4)
# Docs: https://docs.harborframework.com/tasks/configuration
schema_version = "1.4"

[task]
name = "sam10/{pkg_id}"
version = "1.0.0"
description = {_toml_str(title)}
keywords = [{keywords}]
authors = [{{ name = "Swarnnim Agnihotri (team Sam10)" }}]

[metadata]
difficulty = "{spec['difficulty']}"
category = "programming"
archetype = "{archetype}"
base_repo = "shopcore"
base_repo_version = "{BASE_VERSION}"
generated_by = "coding-task-factory"

[agent]
timeout_sec = 900.0

[verifier]
timeout_sec = 300.0
environment_mode = "shared"

[environment]
network_mode = "no-network"
cpus = 1
memory_mb = 2048
storage_mb = 10240
workdir = "/app"
'''


def _dockerfile():
    return '''FROM python:3.12-slim
WORKDIR /app
COPY shopcore/ /app/shopcore/
COPY VERSION /app/VERSION
'''


def _solve_sh():
    return '''#!/bin/bash
# Reference (oracle) solution: install the reference feature implementation.
set -e
cp /solution/feature.py /app/shopcore/feature.py
'''


def _test_sh():
    return '''#!/bin/bash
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
printf '{"reward": %s, "feature": %s, "regression": %s}\\n' \
  "$reward" "$feature_ok" "$regression_ok" > /logs/verifier/reward.json
exit 0
'''


def generate_package(archetype, seed, out_dir, force=False):
    if archetype not in ARCHETYPES:
        raise ValueError(f"unknown archetype: {archetype}")
    spec = ARCHETYPES[archetype]
    params = spec["params"](seed)
    pkg_id = package_id(archetype, seed)
    example = spec["example"](params)
    task_md = spec["task_md"](params, example)
    hseed = heldout_seed(archetype, seed)

    # Safety: never silently delete a non-empty directory outside the
    # packages/ tree (a mistyped --out must not wipe an unrelated tree).
    resolved = os.path.realpath(out_dir)
    packages_root = os.path.realpath(os.path.join(ROOT, "packages"))
    inside_packages = resolved.startswith(packages_root + os.sep)
    if (os.path.isdir(out_dir) and os.listdir(out_dir)
            and not inside_packages and not force):
        raise ValueError(
            f"refusing to overwrite non-empty directory outside packages/: "
            f"{out_dir} (pass force=True / --force to override)")

    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)

    mutants = spec["mutants"](params)

    task_json = {
        "id": pkg_id,
        "title": spec["title"](params),
        "archetype": archetype,
        "seed": seed,
        "difficulty": spec["difficulty"],
        "base_repo": "shopcore",
        "starting_version": BASE_VERSION,
        "parameters": params,
        "heldout_seed": hseed,
        "example": example,
        "anti_shortcut": [
            "Feature tests include seeded randomised held-out cases checked against a separately written oracle; hardcoding the worked example fails.",
            "Tests assert behaviour (amounts, ordering, dicts, raised errors), not source-code strings.",
            "Boundary cases pin every threshold edge (at / below / above).",
            "Mutant implementations prove the tests detect plausible wrong behaviour.",
            "Regression tests protect all base shopcore behaviour.",
        ],
        "mutants": {name: desc for name, (desc, _code) in mutants.items()},
        "harbor": {
            "instruction": "instruction.md",
            "config": "task.toml",
            "environment": "environment/Dockerfile (starter shopcore at /app)",
            "solution": "solution/solve.sh (installs reference feature.py)",
            "verifier": "tests/test.sh (runs feature + regression suites; writes Harbor reward to /logs/verifier/reward.txt and reward.json)",
        },
    }
    _write(os.path.join(out_dir, "task.json"), json.dumps(task_json, indent=2) + "\n")
    _write(os.path.join(out_dir, "task.toml"), _task_toml(pkg_id, archetype, params, spec))
    _write(os.path.join(out_dir, "instruction.md"), task_md)
    _write(os.path.join(out_dir, "TASK.md"), task_md)
    _write(os.path.join(out_dir, "VERSION"), BASE_VERSION + "\n")

    # Harbor environment: starter codebase at /app
    _write(os.path.join(out_dir, "environment", "Dockerfile"), _dockerfile())
    _write(os.path.join(out_dir, "environment", "VERSION"), BASE_VERSION + "\n")
    for rel, content in BASE_FILES.items():
        _write(os.path.join(out_dir, "environment", rel), content)
    _write(os.path.join(out_dir, "environment", "shopcore", "feature.py"), spec["starter"](params))

    # Harbor solution
    _write(os.path.join(out_dir, "solution", "solve.sh"), _solve_sh())
    _write(os.path.join(out_dir, "solution", "feature.py"), spec["reference"](params))

    # Factory trees used by validate.py
    for tree, feature_code in (("starter", spec["starter"](params)),
                               ("reference", spec["reference"](params))):
        for rel, content in BASE_FILES.items():
            _write(os.path.join(out_dir, tree, rel), content)
        _write(os.path.join(out_dir, tree, "shopcore", "feature.py"), feature_code)
        _write(os.path.join(out_dir, tree, "VERSION"), BASE_VERSION + "\n")
        _write(os.path.join(out_dir, tree, "README.md"), BASE_README)

    for name, (_desc, code) in mutants.items():
        _write(os.path.join(out_dir, "mutants", name, "feature.py"), code)
        _write(os.path.join(out_dir, "mutants", name, "README.md"),
               f"# Mutant: {name}\n\n{_desc}\n\nThis is a deliberately wrong/shortcut "
               f"implementation. The feature tests must FAIL against it.\n")

    # Tests (Harbor verifier + factory validator share these)
    _write(os.path.join(out_dir, "tests", "test_feature.py"), spec["tests"](params, hseed))
    _write(os.path.join(out_dir, "tests", "test_regression.py"), REGRESSION_TESTS)
    _write(os.path.join(out_dir, "tests", "test.sh"), _test_sh())
    _write(os.path.join(out_dir, "tests", "__init__.py"), "")

    return {"id": pkg_id, "archetype": archetype, "seed": seed,
            "title": task_json["title"], "out": out_dir, "parameters": params}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Coding Task Factory generator")
    parser.add_argument("--archetype", choices=sorted(ARCHETYPES))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out")
    parser.add_argument("--all-samples", action="store_true")
    parser.add_argument("--list-archetypes", action="store_true")
    parser.add_argument("--force", action="store_true",
                        help="allow overwriting a non-empty --out directory "
                             "outside packages/")
    args = parser.parse_args(argv)

    if args.list_archetypes:
        for name in sorted(ARCHETYPES):
            print(name)
        return 0

    if args.all_samples:
        for archetype, seed in SAMPLE_PLAN:
            out = os.path.join(ROOT, "packages", package_id(archetype, seed))
            info = generate_package(archetype, seed, out)
            print(f"generated {info['id']}: {info['title']}")
        return 0

    if not args.archetype:
        parser.error("--archetype is required (or use --all-samples / --list-archetypes)")
    out = args.out or os.path.join(ROOT, "packages", package_id(args.archetype, args.seed))
    if not os.path.isabs(out):
        out = os.path.join(os.getcwd(), out)
    info = generate_package(args.archetype, args.seed, out, force=args.force)
    print(f"generated {info['id']}: {info['title']}")
    print(f"  -> {info['out']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
