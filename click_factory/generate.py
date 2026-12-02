#!/usr/bin/env python3
"""Deterministic generator for click Harbor task packages.

Usage:
    python3 click_factory/generate.py --archetype envvar --seed 7 \
        --out click_packages/envvar-007
    python3 click_factory/generate.py --all

Generation is fully deterministic per (archetype, seed) and uses no
LLM or network access: seeded rule parameters are baked into
parameterized templates (see archetypes.py).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BASE_TREE = HERE / "base" / "click-8.5.1"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
HARBOR_VERSION = "0.25.0"

sys.path.insert(0, str(HERE))
from archetypes import ARCHETYPES  # noqa: E402

# Default sample set: one package per archetype.
SAMPLES = [
    ("envvar", 7),
    ("optsummary", 11),
    ("progress", 3),
    ("choice", 21),
    ("duration", 5),
    ("table", 9),
]


def _load_reference(source: str, function: str):
    namespace: dict = {}
    exec(compile(source, "<reference>", "exec"), namespace)
    return namespace[function]


def _compute_examples(archetype: str, spec: dict, params: dict, reference_src: str):
    """Return example tuples with expected outputs filled in."""
    fn = _load_reference(reference_src, spec["function"])
    raw = spec["examples"](params)
    filled = []
    if archetype == "envvar":
        for name, environ, kw in raw:
            kwargs = {}
            if "prefix" in kw:
                kwargs["prefix"] = kw.split("=", 1)[1].strip().strip("\"'")
            if "fallback" in kw:
                kwargs["fallback"] = kw.split("=", 1)[1].strip().strip("\"'")
            filled.append((name, environ, kw, fn(name, environ, **kwargs)))
    elif archetype == "optsummary":
        for opts, _ in raw:
            filled.append((opts, fn(opts)))
    elif archetype == "progress":
        for done, total, kw in raw:
            kwargs = {}
            if "width" in kw:
                kwargs["width"] = int(kw.split("=", 1)[1].strip())
            filled.append((done, total, kw, fn(done, total, **kwargs)))
    elif archetype == "choice":
        for value, choices, kw in raw:
            aliases = eval(kw.strip().lstrip(",").strip()) if kw.strip() else None
            filled.append((value, choices, kw, fn(value, choices, aliases)))
    elif archetype == "duration":
        for text, _ in raw:
            filled.append((text, fn(text)))
    elif archetype == "table":
        for rows, kw in raw:
            aligns = None
            if "aligns" in kw:
                aligns = eval(kw.split("=", 1)[1].strip())
            filled.append((rows, kw, fn(rows, aligns=aligns)))
    return filled


def _task_toml(name: str, archetype: str, spec: dict, params: dict) -> str:
    def toml_value(value):
        if value is None:
            return '"none"'
        return json.dumps(value)

    params_toml = "\n".join(
        f"param_{key} = {toml_value(value)}" for key, value in sorted(params.items())
    )
    return f'''# Harbor task configuration (schema 1.4)
# Docs: https://docs.harborframework.com/tasks/configuration
schema_version = "1.4"

# The separate verifier container receives the agent's click package
# tree at its original path, so tests grade the agent's code.
artifacts = ["/app/src/click"]

[task]
name = "sam10/{name}"
version = "1.0.0"
description = "{spec['title']} for pallets/click 8.5.1"
keywords = ["python", "click", "feature-development", "{archetype}"]
authors = [{{ name = "Swarnnim Agnihotri (team Sam10)" }}]

[metadata]
difficulty = "{spec['difficulty']}"
category = "programming"
archetype = "{archetype}"
repository = "pallets/click"
base_commit = "{BASE_COMMIT}"
base_version = "8.5.1"
harbor_version = "{HARBOR_VERSION}"
generated_by = "coding-task-factory/click_factory"
{params_toml}

[agent]
timeout_sec = 1800.0

[verifier]
timeout_sec = 900.0
environment_mode = "separate"

[environment]
network_mode = "no-network"
cpus = 2
memory_mb = 4096
storage_mb = 10240
workdir = "/app"
'''


DOCKERFILE = '''FROM python:3.12-slim

# Entire click starter repo, pinned at base commit
# cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (tag 8.5.1).
COPY click-8.5.1 /app
WORKDIR /app

# Test tooling is installed at image build time only; evaluation runs
# offline. click itself is NOT pip-installed: the agent edits /app/src
# and PYTHONPATH points at it, so edits take effect immediately.
# A minimal dist-info stub lets importlib.metadata report click 8.5.1
# (one upstream test reads it) without installing the package.
RUN pip install --no-cache-dir "pytest==8.3.4" \\
    && python -c "import sysconfig, pathlib; p = pathlib.Path(sysconfig.get_paths()['purelib']) / 'click-8.5.1.dist-info'; p.mkdir(exist_ok=True); (p / 'METADATA').write_text('Metadata-Version: 2.1\\nName: click\\nVersion: 8.5.1\\n'); (p / 'RECORD').write_text('')"

ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
'''

SOLVE_SH = '''#!/usr/bin/env bash
# Install the reference implementation. Idempotent: safe to re-run.
set -euo pipefail
APP_DIR="${APP_DIR:-/app}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$APP_DIR/src/click"
cp "$SCRIPT_DIR/_taskfeat.py" "$APP_DIR/src/click/_taskfeat.py"
echo "reference implementation installed to $APP_DIR/src/click/_taskfeat.py"
'''

TEST_SH_TEMPLATE = '''#!/usr/bin/env bash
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

python -m pytest "$TESTS_DIR/__TEST_FILE__" -q -p no:cacheprovider \\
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
'''


def generate(archetype: str, seed: int, out: Path) -> dict:
    spec = ARCHETYPES[archetype]
    params = spec["params"](seed)
    reference_src = spec["reference"](params)
    examples = _compute_examples(archetype, spec, params, reference_src)
    name = out.name

    if out.exists():
        shutil.rmtree(out)
    (out / "environment").mkdir(parents=True)
    (out / "solution").mkdir()
    (out / "tests").mkdir()
    (out / "reference").mkdir()
    (out / "mutants").mkdir()

    # Vendored click starter tree (entire repo at base_commit).
    shutil.copytree(
        BASE_TREE,
        out / "environment" / "click-8.5.1",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    (out / "environment" / "Dockerfile").write_text(DOCKERFILE)

    (out / "task.toml").write_text(_task_toml(name, archetype, spec, params))
    (out / "instruction.md").write_text(spec["instruction"](params, examples))

    test_file = f"test_{archetype}.py"
    (out / "tests" / test_file).write_text(spec["tests"](params))
    (out / "tests" / "test.sh").write_text(
        TEST_SH_TEMPLATE.replace("__TEST_FILE__", test_file)
    )

    (out / "solution" / "solve.sh").write_text(SOLVE_SH)
    (out / "solution" / "_taskfeat.py").write_text(reference_src)
    (out / "reference" / "_taskfeat.py").write_text(reference_src)

    mutants = spec["mutants"](params, examples)
    for mutant_name, (source, description) in mutants.items():
        mdir = out / "mutants" / mutant_name
        mdir.mkdir()
        (mdir / "_taskfeat.py").write_text(source)
        (mdir / "README.md").write_text(
            f"# Mutant: {mutant_name}\n\n{description}\n"
        )

    manifest = {
        "name": name,
        "archetype": archetype,
        "seed": seed,
        "title": spec["title"],
        "function": spec["function"],
        "difficulty": spec["difficulty"],
        "repository": "pallets/click",
        "base_commit": BASE_COMMIT,
        "base_version": "8.5.1",
        "harbor_version": HARBOR_VERSION,
        "params": params,
        "test_file": test_file,
        "mutants": sorted(mutants.keys()),
        "randomised_oracle_cases": 40,
        "generated_by": "coding-task-factory/click_factory (deterministic Python, no LLM at generation time)",
    }
    (out / "task.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archetype", choices=sorted(ARCHETYPES))
    parser.add_argument("--seed", type=int)
    parser.add_argument("--out")
    parser.add_argument("--all", action="store_true", help="generate the 6 sample packages")
    args = parser.parse_args()

    if not BASE_TREE.exists():
        print(f"vendored click tree missing: {BASE_TREE}", file=sys.stderr)
        return 2

    if args.all:
        for archetype, seed in SAMPLES:
            out = REPO / "click_packages" / f"{archetype}-{seed:03d}"
            manifest = generate(archetype, seed, out)
            print(f"generated {out.name}: {manifest['title']} (seed {seed})")
        return 0

    if not (args.archetype and args.seed is not None and args.out):
        parser.error("--archetype, --seed and --out are required (or use --all)")
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO / out
    manifest = generate(args.archetype, args.seed, out)
    print(f"generated {out}: {manifest['title']} (seed {args.seed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
