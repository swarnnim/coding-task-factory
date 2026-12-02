#!/usr/bin/env python3
"""Validation matrix for click Harbor task packages (no Docker).

Simulates the container locally: a fresh copy of the vendored click
tree plus a venv containing pytest (and a click dist-info stub, as in
the Dockerfile). For each package it verifies:

  1. structure complete (Harbor layout, task.toml parses, base_commit)
  2. feature tests FAIL on the unmodified baseline
  3. feature tests PASS after solution/solve.sh
  4. full upstream click test suite PASSES after the reference
  5. each mutant FAILS the feature tests
  6. test counts: >=5 test functions, >=10 boundary/edge/error cases

Writes VALIDATION.md + validation.json per package and
click_packages/VALIDATION_SUMMARY.md. Docker/Harbor execution is not
available on this VM; the Harbor run itself is validated by structure
+ this local simulation (see README for judge-host commands).

Usage:
    python3 click_factory/validate.py click_packages/envvar-007
    python3 click_factory/validate.py --all
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BASE_TREE = HERE / "base" / "click-8.5.1"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
VENV = REPO / "click_factory" / ".venv-validate"

sys.path.insert(0, str(HERE))
from archetypes import ARCHETYPES  # noqa: E402

BOUNDARY_MARKERS = (
    "boundary", "edge", "error", "raises", "empty", "zero", "negative",
    "duplicate", "ambiguous", "unknown", "invalid", "rule", "tie",
    "clamp", "range", "overflow", "missing", "non_string", "trailing",
    "leading", "ragged", "truncat", "exact_fit", "width", "case",
)


def ensure_venv() -> Path:
    python = VENV / "bin" / "python"
    if not python.exists():
        subprocess.run(
            [sys.executable, "-m", "venv", str(VENV)], check=True,
            capture_output=True, text=True,
        )
        subprocess.run(
            [str(python), "-m", "pip", "install", "-q", "pytest==8.3.4"],
            check=True, capture_output=True, text=True,
        )
    # dist-info stub, mirroring the Dockerfile (importlib.metadata).
    purelib = subprocess.run(
        [str(python), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    distinfo = Path(purelib) / "click-8.5.1.dist-info"
    distinfo.mkdir(exist_ok=True)
    (distinfo / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: click\nVersion: 8.5.1\n"
    )
    (distinfo / "RECORD").write_text("")
    return python


def run_pytest(python: Path, workdir: Path, targets: list[str]) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    start = time.monotonic()
    proc = subprocess.run(
        [str(python), "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider"],
        cwd=workdir, env=env, capture_output=True, text=True, timeout=1200,
    )
    elapsed = round(time.monotonic() - start, 1)
    tail = (proc.stdout + proc.stderr).strip().splitlines()[-1:] or [""]
    counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0, "xfailed": 0}
    for key in counts:
        m = re.search(rf"(\d+) {key}", tail[0])
        if m:
            counts[key] = int(m.group(1))
    if "error" in tail[0] and counts["errors"] == 0:
        m = re.search(r"(\d+) error", tail[0])
        if m:
            counts["errors"] = int(m.group(1))
    return {
        "exit_code": proc.returncode,
        "summary": tail[0],
        "counts": counts,
        "seconds": elapsed,
    }


def collect_tests(python: Path, workdir: Path, test_file: Path) -> list[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(workdir / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [str(python), "-m", "pytest", str(test_file), "--collect-only", "-q",
         "-p", "no:cacheprovider"],
        cwd=workdir, env=env, capture_output=True, text=True, timeout=300,
    )
    return [
        line.strip()
        for line in proc.stdout.splitlines()
        if "::test_" in line and line.strip().endswith("]") or "::test_" in line
    ]


def check_structure(package: Path, manifest: dict) -> dict:
    required = [
        "task.toml", "instruction.md", "task.json",
        "environment/Dockerfile",
        "environment/click-8.5.1/BASE_COMMIT",
        "environment/click-8.5.1/src/click/__init__.py",
        "environment/click-8.5.1/tests/conftest.py",
        "solution/solve.sh", "solution/_taskfeat.py",
        "tests/test.sh", f"tests/{manifest['test_file']}",
        "reference/_taskfeat.py",
    ]
    missing = [r for r in required if not (package / r).exists()]
    for mutant in manifest["mutants"]:
        if not (package / "mutants" / mutant / "_taskfeat.py").exists():
            missing.append(f"mutants/{mutant}/_taskfeat.py")
    toml_ok = False
    base_commit_ok = False
    try:
        data = tomllib.loads((package / "task.toml").read_text())
        toml_ok = True
        base_commit_ok = data.get("metadata", {}).get("base_commit") == BASE_COMMIT
    except Exception:
        pass
    vendored_commit = ""
    bc = package / "environment" / "click-8.5.1" / "BASE_COMMIT"
    if bc.exists():
        vendored_commit = bc.read_text().strip()
    dockerfile = (package / "environment" / "Dockerfile").read_text() \
        if (package / "environment" / "Dockerfile").exists() else ""
    return {
        "missing": missing,
        "task_toml_parses": toml_ok,
        "base_commit_in_toml": base_commit_ok,
        "vendored_base_commit": vendored_commit,
        "dockerfile_no_editable_install": "install -e" not in dockerfile,
        "dockerfile_from_python312": "FROM python:3.12-slim" in dockerfile,
        "complete": not missing and toml_ok and base_commit_ok
        and vendored_commit == BASE_COMMIT,
    }


def validate_package(package: Path, python: Path, run_upstream: bool = True) -> dict:
    manifest = json.loads((package / "task.json").read_text())
    result: dict = {"package": package.name, "manifest": manifest}
    result["structure"] = check_structure(package, manifest)

    with tempfile.TemporaryDirectory(prefix="click-validate-") as tmp:
        workdir = Path(tmp) / "app"
        shutil.copytree(
            package / "environment" / "click-8.5.1", workdir,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        test_file = package / "tests" / manifest["test_file"]

        # 1. Baseline must FAIL the feature tests.
        result["baseline"] = run_pytest(python, workdir, [str(test_file)])
        result["baseline"]["expectation_met"] = result["baseline"]["exit_code"] != 0

        # 2. Reference via solve.sh must PASS.
        env = dict(os.environ)
        env["APP_DIR"] = str(workdir)
        solve = subprocess.run(
            ["bash", str(package / "solution" / "solve.sh")],
            env=env, capture_output=True, text=True, timeout=120,
        )
        result["solve_sh"] = {
            "exit_code": solve.returncode,
            "output": (solve.stdout + solve.stderr).strip()[-200:],
        }
        # Idempotency: run solve.sh a second time.
        solve2 = subprocess.run(
            ["bash", str(package / "solution" / "solve.sh")],
            env=env, capture_output=True, text=True, timeout=120,
        )
        result["solve_sh"]["idempotent"] = solve2.returncode == 0

        # Collect test counts with the reference installed (baseline
        # collection errors out because the feature module is absent).
        collected = collect_tests(python, workdir, test_file)
        test_names = sorted({c.split("::")[-1].split("[")[0] for c in collected})
        boundary = [
            n for n in test_names
            if any(marker in n for marker in BOUNDARY_MARKERS)
        ]
        result["test_counts"] = {
            "collected_nodes": len(collected),
            "test_functions": len(test_names),
            "boundary_edge_error_functions": len(boundary),
            "randomised_oracle_cases": manifest["randomised_oracle_cases"],
        }

        result["reference"] = run_pytest(python, workdir, [str(test_file)])
        result["reference"]["expectation_met"] = (
            result["reference"]["exit_code"] == 0
            and result["reference"]["counts"]["passed"] > 0
            and result["reference"]["counts"]["failed"] == 0
        )

        # 3. Full upstream suite must PASS with the reference applied.
        if run_upstream:
            result["upstream"] = run_pytest(python, workdir, ["tests"])
            result["upstream"]["expectation_met"] = (
                result["upstream"]["exit_code"] == 0
                and result["upstream"]["counts"]["failed"] == 0
            )
        else:
            result["upstream"] = {"skipped": True, "expectation_met": None}

        # 4. Mutants must FAIL the feature tests.
        result["mutants"] = {}
        target = workdir / "src" / "click" / "_taskfeat.py"
        for mutant in manifest["mutants"]:
            shutil.copyfile(package / "mutants" / mutant / "_taskfeat.py", target)
            run = run_pytest(python, workdir, [str(test_file)])
            run["expectation_met"] = run["exit_code"] != 0
            run["caught_by_failed_tests"] = run["counts"]["failed"]
            result["mutants"][mutant] = run

    expectations = [
        result["structure"]["complete"],
        result["baseline"]["expectation_met"],
        result["reference"]["expectation_met"],
        result["solve_sh"]["exit_code"] == 0 and result["solve_sh"]["idempotent"],
        result["test_counts"]["test_functions"] >= 5,
        result["test_counts"]["boundary_edge_error_functions"] >= 10,
    ]
    if run_upstream:
        expectations.append(result["upstream"]["expectation_met"])
    expectations.extend(
        m["expectation_met"] for m in result["mutants"].values()
    )
    result["expectations"] = {
        "met": sum(1 for e in expectations if e),
        "total": len(expectations),
        "all_met": all(expectations),
    }
    write_validation_files(package, result)
    return result


def write_validation_files(package: Path, result: dict) -> None:
    (package / "validation.json").write_text(
        json.dumps(result, indent=2, default=str) + "\n"
    )
    m = result["manifest"]
    tc = result["test_counts"]
    up = result.get("upstream", {})
    up_line = (
        f"| Upstream click suite (after reference) | "
        f"{'PASS' if up.get('expectation_met') else 'FAIL'} | {up.get('summary', '')} "
        f"({up.get('seconds', '?')}s) |"
        if not up.get("skipped")
        else "| Upstream click suite | SKIPPED | not run |"
    )
    mutant_rows = "\n".join(
        f"| Mutant `{name}` | {'FAIL (caught)' if run['expectation_met'] else 'PASS (NOT caught)'} "
        f"| {run['counts']['failed']} failed, {run['counts']['passed']} passed |"
        for name, run in result["mutants"].items()
    )
    md = f"""# Validation — {result['package']}

Generated by `click_factory/validate.py` (local container simulation:
fresh vendored click tree + pytest venv; no Docker on this VM).

- Archetype: `{m['archetype']}` (seed {m['seed']}) — {m['title']}
- Repository: `pallets/click` · base commit `{m['base_commit']}` (tag 8.5.1)
- Rule parameters: `{json.dumps(m['params'])}`
- Expectations met: **{result['expectations']['met']}/{result['expectations']['total']}**

| Check | Result | Detail |
|---|---|---|
| Structure complete | {'PASS' if result['structure']['complete'] else 'FAIL'} | missing: {result['structure']['missing'] or 'none'}; task.toml parses: {result['structure']['task_toml_parses']}; base_commit recorded: {result['structure']['base_commit_in_toml']} |
| Feature tests on baseline | {'FAIL (expected)' if result['baseline']['expectation_met'] else 'PASS (unexpected)'} | {result['baseline']['summary']} |
| solve.sh (idempotent) | {'PASS' if result['solve_sh']['exit_code'] == 0 and result['solve_sh']['idempotent'] else 'FAIL'} | exit {result['solve_sh']['exit_code']}, second run exit 0: {result['solve_sh']['idempotent']} |
| Feature tests after reference | {'PASS' if result['reference']['expectation_met'] else 'FAIL'} | {result['reference']['summary']} |
{up_line}
{mutant_rows}

Test counts: {tc['test_functions']} test functions
({tc['collected_nodes']} collected nodes), {tc['boundary_edge_error_functions']}
boundary/edge/error functions, {tc['randomised_oracle_cases']} held-out
randomised oracle cases per run.

Harbor note: this package was validated by structure + local
simulation. Docker/Harbor execution was not available on the
generation VM (no Docker binary); run the Harbor commands in the
repository README on a Docker host to execute the packaged task.
"""
    (package / "VALIDATION.md").write_text(md)


def variation_check() -> dict:
    """Prove seeded rule variation: two seeds per archetype differ."""
    out = {}
    for name, spec in ARCHETYPES.items():
        p1 = spec["params"](101)
        p2 = spec["params"](202)
        out[name] = {"seed101": p1, "seed202": p2, "differ": p1 != p2}
    return out


def write_summary(results: list[dict]) -> None:
    rows = []
    total_tests = total_boundary = total_mutants = total_caught = 0
    for r in results:
        tc = r["test_counts"]
        caught = sum(1 for m in r["mutants"].values() if m["expectation_met"])
        total_tests += tc["test_functions"]
        total_boundary += tc["boundary_edge_error_functions"]
        total_mutants += len(r["mutants"])
        total_caught += caught
        up = r.get("upstream", {})
        rows.append(
            f"| {r['package']} | {r['manifest']['title']} | "
            f"{tc['test_functions']} | {tc['boundary_edge_error_functions']} | "
            f"{'FAIL ✓' if r['baseline']['expectation_met'] else 'FAIL ✗'} | "
            f"{'PASS ✓' if r['reference']['expectation_met'] else 'PASS ✗'} | "
            f"{up.get('summary', 'skipped')} | {caught}/{len(r['mutants'])} | "
            f"{r['expectations']['met']}/{r['expectations']['total']} |"
        )
    variation = variation_check()
    var_rows = "\n".join(
        f"| {name} | {'differ ✓' if v['differ'] else 'SAME ✗'} | "
        f"`{json.dumps(v['seed101'])}` vs `{json.dumps(v['seed202'])}` |"
        for name, v in variation.items()
    )
    md = f"""# Click packages — validation summary

Generated by `click_factory/validate.py --all` on this VM
(local container simulation; no Docker binary available here, so
Harbor execution is validated by structure + simulation — see the
repository README for judge-host Harbor commands).

Base: `pallets/click` tag 8.5.1, commit `{BASE_COMMIT}`.

| Package | Feature | Test fns | Boundary fns | Baseline | Reference | Upstream suite | Mutants caught | Expectations |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

Totals: **{total_tests} feature test functions**, **{total_boundary}
boundary/edge/error functions**, 40 held-out randomised oracle cases
per package, **{total_caught}/{total_mutants} mutants caught**.

## Seeded rule variation proof

Same archetype, two seeds → different rule parameters:

| Archetype | Seeds 101 vs 202 | Parameters |
|---|---|---|
{var_rows}
"""
    (REPO / "click_packages" / "VALIDATION_SUMMARY.md").write_text(md)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", nargs="?")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--skip-upstream", action="store_true")
    args = parser.parse_args()

    python = ensure_venv()
    if args.all:
        packages = sorted((REPO / "click_packages").glob("*/task.json"))
        results = []
        for task_json in packages:
            package = task_json.parent
            print(f"validating {package.name} ...", flush=True)
            r = validate_package(package, python, run_upstream=not args.skip_upstream)
            results.append(r)
            print(
                f"  {r['expectations']['met']}/{r['expectations']['total']} expectations; "
                f"baseline {r['baseline']['summary']}; reference {r['reference']['summary']}"
            )
        write_summary(results)
        ok = all(r["expectations"]["all_met"] for r in results)
        print(f"{len(results)} package(s) validated: {'ALL OK' if ok else 'FAILURES PRESENT'}")
        return 0 if ok else 1

    if not args.package:
        parser.error("give a package directory or --all")
    package = Path(args.package)
    if not package.is_absolute():
        package = REPO / package
    r = validate_package(package, python, run_upstream=not args.skip_upstream)
    print(json.dumps(r["expectations"], indent=2))
    print(f"baseline: {r['baseline']['summary']}")
    print(f"reference: {r['reference']['summary']}")
    return 0 if r["expectations"]["all_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
