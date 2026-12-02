"""Factory tests: determinism, meaningful variation, package completeness,
and validator expectations on a freshly generated package."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from factory.archetypes import ARCHETYPES
from factory.generate import generate_package
from factory.validate import validate_package


class TestDeterminism(unittest.TestCase):
    def test_same_seed_same_params(self):
        for name, spec in ARCHETYPES.items():
            self.assertEqual(spec["params"](7), spec["params"](7), name)

    def test_different_seeds_vary_rules(self):
        for name, spec in ARCHETYPES.items():
            seen = {json.dumps(spec["params"](s), sort_keys=True) for s in range(1, 9)}
            self.assertGreater(len(seen), 1, f"{name} does not vary by seed")

    def test_discount_variation_is_meaningful(self):
        # Across seeds, at least two rule fields must change (not just names).
        param_sets = [ARCHETYPES["discount"]["params"](s) for s in range(1, 11)]
        fields = ["percent", "min_spend", "eligible_category", "expiry", "cap"]
        varying = [f for f in fields if len({str(p[f]) for p in param_sets}) > 1]
        self.assertGreaterEqual(len(varying), 2, varying)


class TestPackageCompleteness(unittest.TestCase):
    def test_generated_package_has_all_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pkg")
            info = generate_package("discount", 3, out)
            required = [
                "task.json", "task.toml", "instruction.md", "TASK.md", "VERSION",
                "environment/Dockerfile", "environment/shopcore/feature.py",
                "solution/solve.sh", "solution/feature.py",
                "starter/shopcore/feature.py", "reference/shopcore/feature.py",
                "tests/test_feature.py", "tests/test_regression.py", "tests/test.sh",
            ]
            for rel in required:
                self.assertTrue(os.path.exists(os.path.join(out, rel)), rel)
            with open(os.path.join(out, "task.json"), encoding="utf-8") as fh:
                task = json.load(fh)
            self.assertEqual(task["starting_version"], "1.0.0")
            self.assertEqual(len(task["mutants"]), 3)
            for mutant in task["mutants"]:
                self.assertTrue(os.path.exists(
                    os.path.join(out, "mutants", mutant, "feature.py")), mutant)
            self.assertEqual(info["id"], "discount-003")

    def test_task_toml_has_harbor_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pkg")
            generate_package("loyalty", 2, out)
            with open(os.path.join(out, "task.toml"), encoding="utf-8") as fh:
                toml = fh.read()
            for marker in ('schema_version = "1.4"', "[task]", "[metadata]",
                           "[agent]", "[verifier]", "[environment]",
                           'environment_mode = "shared"'):
                self.assertIn(marker, toml)


class TestValidatorExpectations(unittest.TestCase):
    def test_fresh_package_validates(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pkg")
            generate_package("inventory", 4, out)
            report = validate_package(out)
            self.assertTrue(report["ok"], report["expectations"])
            self.assertTrue(os.path.exists(os.path.join(out, "VALIDATION.md")))
            self.assertTrue(os.path.exists(os.path.join(out, "validation.json")))


class TestHarborRewardAndSafety(unittest.TestCase):
    def test_generated_test_sh_writes_harbor_reward(self):
        # Harbor grades by /logs/verifier/reward.txt; a verifier that
        # writes no reward file scores 0, so the generated test.sh must
        # write both reward.txt and the reward.json breakdown.
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pkg")
            generate_package("discount", 3, out)
            with open(os.path.join(out, "tests", "test.sh"), encoding="utf-8") as fh:
                test_sh = fh.read()
            self.assertIn("/logs/verifier/reward.txt", test_sh)
            self.assertIn("/logs/verifier/reward.json", test_sh)

    def test_validator_enforces_mutant_regression(self):
        # Mutants must fail feature tests AND pass regression tests;
        # the validator must enforce both, and report the dataset
        # metrics (FAIL_TO_PASS / PASS_TO_PASS / discrimination).
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "pkg")
            generate_package("inventory", 4, out)
            report = validate_package(out)
            labels = [e["label"] for e in report["expectations"]]
            mutant_regression = [label for label in labels
                                 if label.startswith("mutant ")
                                 and label.endswith("passes regression tests")]
            self.assertEqual(len(mutant_regression), 3, labels)
            self.assertTrue(report["ok"], report["expectations"])
            self.assertGreater(report["fail_to_pass_count"], 0)
            self.assertEqual(report["pass_to_pass_count"], 9)
            self.assertGreaterEqual(report["discrimination"], 1)

    def test_generate_refuses_out_of_tree_overwrite(self):
        # A non-empty directory outside packages/ must not be silently
        # deleted by generation; force=True is the explicit override.
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "existing")
            os.makedirs(out)
            with open(os.path.join(out, "keep.txt"), "w", encoding="utf-8") as fh:
                fh.write("do not delete")
            with self.assertRaises(ValueError):
                generate_package("discount", 3, out)
            self.assertTrue(os.path.exists(os.path.join(out, "keep.txt")))
            generate_package("discount", 3, out, force=True)
            self.assertTrue(os.path.exists(os.path.join(out, "task.json")))


if __name__ == "__main__":
    unittest.main()
