"""Validate Coding Task Factory packages.

For each package this proves, by actually running the tests:
  - starter:   feature tests FAIL (missing feature detected),
               regression tests PASS (base behaviour intact)
  - reference: feature tests PASS, regression tests PASS
  - each mutant: feature tests FAIL (wrong/shortcut behaviour detected;
               the failing test names are recorded) and regression tests
               PASS (mutants are wrong about the feature, not the base)

Also computes dataset metrics: FAIL_TO_PASS / PASS_TO_PASS counts and
discrimination (the weakest mutant's catching-test count).

Writes VALIDATION.md and validation.json into the package directory.
Exits non-zero if any expectation is violated.

Usage:
  python3 factory/validate.py packages/discount-007
  python3 factory/validate.py --all             (skips demo-* packages)
  python3 factory/validate.py --all --include-demo
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAIL_RE = re.compile(r"^(?:FAIL|ERROR):\s+(\S+)", re.MULTILINE)
RAN_RE = re.compile(r"Ran (\d+) tests?")


def run_suite(package_dir, variant_shopcore, test_file):
    """Run one test file against a shopcore tree. Returns result dict."""
    with tempfile.TemporaryDirectory(prefix="ctf-validate-") as tmp:
        shutil.copytree(variant_shopcore, os.path.join(tmp, "shopcore"))
        tests_dir = os.path.join(tmp, "tests")
        os.makedirs(tests_dir)
        shutil.copy(os.path.join(package_dir, "tests", test_file),
                    os.path.join(tests_dir, test_file))
        _write_empty(os.path.join(tests_dir, "__init__.py"))
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", f"tests.{test_file[:-3]}", "-v"],
            cwd=tmp, capture_output=True, text=True, timeout=120)
        output = proc.stdout + proc.stderr
        ran = RAN_RE.search(output)
        return {
            "passed": proc.returncode == 0,
            "tests_run": int(ran.group(1)) if ran else 0,
            "failing_tests": FAIL_RE.findall(output),
            "returncode": proc.returncode,
        }


def _write_empty(path):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("")


def validate_package(package_dir):
    package_dir = os.path.abspath(package_dir)
    with open(os.path.join(package_dir, "task.json"), encoding="utf-8") as fh:
        task = json.load(fh)

    variants = {
        "starter": os.path.join(package_dir, "starter", "shopcore"),
        "reference": os.path.join(package_dir, "reference", "shopcore"),
    }
    mutant_names = sorted(task.get("mutants", {}).keys())
    for name in mutant_names:
        # Mutant tree = starter base + mutant feature.py
        variants[f"mutant:{name}"] = None  # built below in a temp tree

    results = {}
    for name, shopcore in variants.items():
        if shopcore is None:
            mutant_name = name.split(":", 1)[1]
            with tempfile.TemporaryDirectory(prefix="ctf-mutant-") as tmp:
                tree = os.path.join(tmp, "shopcore")
                shutil.copytree(os.path.join(package_dir, "starter", "shopcore"), tree)
                shutil.copy(os.path.join(package_dir, "mutants", mutant_name, "feature.py"),
                            os.path.join(tree, "feature.py"))
                results[name] = {
                    "feature": run_suite(package_dir, tree, "test_feature.py"),
                    "regression": run_suite(package_dir, tree, "test_regression.py"),
                }
        else:
            results[name] = {
                "feature": run_suite(package_dir, shopcore, "test_feature.py"),
                "regression": run_suite(package_dir, shopcore, "test_regression.py"),
            }

    expectations = []
    def expect(label, condition):
        expectations.append({"label": label, "ok": bool(condition)})

    expect("starter fails feature tests", not results["starter"]["feature"]["passed"])
    expect("starter passes regression tests", results["starter"]["regression"]["passed"])
    expect("reference passes feature tests", results["reference"]["feature"]["passed"])
    expect("reference passes regression tests", results["reference"]["regression"]["passed"])
    for name in mutant_names:
        expect(f"mutant {name} fails feature tests",
               not results[f"mutant:{name}"]["feature"]["passed"])
        # Mutants must be wrong about the feature, not about the base:
        # a mutant that also broke base behaviour would be caught for
        # the wrong reason, so enforce regression passage explicitly.
        expect(f"mutant {name} passes regression tests",
               results[f"mutant:{name}"]["regression"]["passed"])

    ok = all(e["ok"] for e in expectations)

    # Dataset metrics in SWE-bench terms: feature tests are
    # FAIL_TO_PASS (fail on the starter, pass on the reference);
    # regression tests are PASS_TO_PASS (pass on both). Discrimination
    # is the weakest mutant's catching-test count — how many tests
    # stand between the easiest shortcut and a pass.
    fail_to_pass = results["starter"]["feature"]["failing_tests"]
    starter_reg_fail = set(results["starter"]["regression"]["failing_tests"])
    reference_reg_fail = set(results["reference"]["regression"]["failing_tests"])
    regression_run = results["reference"]["regression"]["tests_run"]
    pass_to_pass_count = regression_run - len(starter_reg_fail | reference_reg_fail)
    caught_by_count = {
        name: len(results[f"mutant:{name}"]["feature"]["failing_tests"])
        for name in mutant_names
    }
    discrimination = min(caught_by_count.values()) if caught_by_count else 0

    report = {
        "package": task["id"],
        "archetype": task["archetype"],
        "seed": task["seed"],
        "ok": ok,
        "expectations": expectations,
        "fail_to_pass": fail_to_pass,
        "fail_to_pass_count": len(fail_to_pass),
        "pass_to_pass_count": pass_to_pass_count,
        "mutants_caught_by_count": caught_by_count,
        "discrimination": discrimination,
        "variants": results,
        "python": sys.version.split()[0],
    }
    _write_report(package_dir, task, report)
    return report


def _mark(passed):
    return "PASS" if passed else "FAIL"


def _write_report(package_dir, task, report):
    with open(os.path.join(package_dir, "validation.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
        fh.write("\n")

    lines = [
        f"# Validation evidence — {task['id']}",
        "",
        f"Task: {task['title']}  ",
        f"Archetype: `{task['archetype']}` · seed {task['seed']} · base repo "
        f"{task['base_repo']} v{task['starting_version']} · Python {report['python']}",
        "",
        "Generated by `factory/validate.py` by running the package tests "
        "against each implementation variant (not hand-written).",
        "",
        f"FAIL_TO_PASS (feature tests failing on starter, passing on "
        f"reference): **{report['fail_to_pass_count']}** · "
        f"PASS_TO_PASS (regression tests passing on both): "
        f"**{report['pass_to_pass_count']}** · "
        f"Discrimination (weakest mutant caught by): "
        f"**{report['discrimination']} test(s)**",
        "",
        "| Variant | Feature tests | Regression tests |",
        "|---|---|---|",
    ]
    for name, res in report["variants"].items():
        f, r = res["feature"], res["regression"]
        lines.append(f"| {name} | {_mark(f['passed'])} ({f['tests_run']} run) "
                     f"| {_mark(r['passed'])} ({r['tests_run']} run) |")
    lines += ["", "## Expectations", ""]
    for e in report["expectations"]:
        lines.append(f"- {'OK' if e['ok'] else 'VIOLATED'}: {e['label']}")
    lines += ["", "## Which tests catch each mutant", ""]
    for name, desc in task.get("mutants", {}).items():
        failing = report["variants"][f"mutant:{name}"]["feature"]["failing_tests"]
        lines.append(f"- **{name}** — {desc}")
        lines.append(f"  Caught by: {', '.join(failing) if failing else '(none — VIOLATION)'}")
    starter_failing = report["variants"]["starter"]["feature"]["failing_tests"]
    lines += ["", "## Starter (feature missing) is caught by", "",
              ", ".join(starter_failing) if starter_failing else "(none — VIOLATION)",
              "", f"## Overall: {'ALL EXPECTATIONS MET' if report['ok'] else 'EXPECTATIONS VIOLATED'}", ""]
    with open(os.path.join(package_dir, "VALIDATION.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def print_summary(report):
    print(f"{report['package']}: {'OK' if report['ok'] else 'VIOLATED'}")
    for name, res in report["variants"].items():
        f, r = res["feature"], res["regression"]
        print(f"  {name:<28} feature={_mark(f['passed'])} ({f['tests_run']})  "
              f"regression={_mark(r['passed'])} ({r['tests_run']})")
        if name.startswith("mutant:"):
            print(f"    caught by: {', '.join(f['failing_tests'])}")
    print(f"  FAIL_TO_PASS={report['fail_to_pass_count']}  "
          f"PASS_TO_PASS={report['pass_to_pass_count']}  "
          f"discrimination={report['discrimination']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Coding Task Factory packages")
    parser.add_argument("package", nargs="?")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--include-demo", action="store_true",
                        help="with --all, also validate demo-* packages "
                             "left behind by demo.sh")
    args = parser.parse_args(argv)

    if args.all:
        packages_root = os.path.join(ROOT, "packages")
        dirs = sorted(os.path.join(packages_root, d) for d in os.listdir(packages_root)
                      if os.path.exists(os.path.join(packages_root, d, "task.json"))
                      and (args.include_demo or not d.startswith("demo-")))
    elif args.package:
        dirs = [args.package]
    else:
        parser.error("give a package directory or --all")

    all_ok = True
    for d in dirs:
        report = validate_package(d)
        print_summary(report)
        all_ok = all_ok and report["ok"]
    print(f"\n{len(dirs)} package(s) validated: {'ALL OK' if all_ok else 'FAILURES PRESENT'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
