# Coding Task Factory — Innodata AI Hackathon, Track 1

**Tests that AI models can't shortcut.** A reusable pipeline that turns a
working codebase into realistic feature-development tasks for evaluating
AI coding systems — each package ships with clear requirements, a
reference implementation, feature + regression tests, deliberately wrong
"mutant" implementations, and machine-generated validation evidence
proving the tests actually catch missing and incorrect behaviour.

- Team: **Sam10** (solo) · Track 1: Coding Task Factory
- Base repository: `shopcore` v1.0.0 (in `base_repo/`)
- Stack: Python 3.12 standard library only — zero cost, no dependencies
- Package format: Harbor task layout (see *Harbor alignment* below)

## Quick start

```bash
# Live demo: generate a FRESH package (new seed) and validate it end-to-end
./demo.sh                # seed 42, discount archetype
./demo.sh 99 shipping_tax

# Generate one package
python3 factory/generate.py --archetype discount --seed 7 --out packages/discount-007

# Generate all sample packages
python3 factory/generate.py --all-samples

# Validate one package / all packages (writes VALIDATION.md + validation.json)
python3 factory/validate.py packages/discount-007
python3 factory/validate.py --all

# Factory's own tests (determinism, variation, completeness, validator)
python3 -m unittest discover -s tests -v
```

## How it works

```
 base_repo/shopcore v1.0.0        factory/archetypes.py
 (cart, inventory, search,   ──►  5 archetypes × seeded rule parameters
  models + regression tests)      (thresholds, rates, caps, interactions)
                                        │
                                        ▼
                          factory/generate.py  (deterministic per seed)
                                        │
        ┌───────────────────────────────┼───────────────────────────────┐
        ▼                               ▼                               ▼
  instruction.md / TASK.md      starter/  reference/  mutants/     tests/
  task.toml  task.json          (feature absent / implemented /    feature tests:
  environment/Dockerfile         3 wrong variants)                  boundaries +
  solution/solve.sh                                                 held-out oracle
                                        │                           regression tests
                                        ▼
                          factory/validate.py
              runs every variant against every test suite and proves:
              starter FAILS feature · reference PASSES all · mutants FAIL
                                        │
                                        ▼
                    VALIDATION.md + validation.json (evidence)
```

### The five archetypes (meaningful rule variation, not renaming)

| Archetype | Feature the agent must build | Rules that vary by seed |
|---|---|---|
| `discount` | Discount code with eligibility | code, % off, eligible category, minimum eligible spend, expiry date, discount cap (or none) |
| `shipping_tax` | Checkout totals | regional tax rates, free-shipping threshold, flat + per-item shipping, items included, whether shipping is taxed — all interacting with an already-applied discount |
| `inventory` | Stock reservation | per-customer cap, atomic all-or-nothing vs partial reservation with deterministic SKU-order allocation |
| `search_ranking` | Ranked product search | exact/prefix/substring/category points, rating threshold + bonus, in-stock bonus, filters, tie-breaks |
| `loyalty` | Loyalty points | earn rate per full INR 100, point value, minimum redemption, max redemption % of subtotal |

### Why the tests can't be shortcut

1. **Held-out randomised oracle cases.** Every feature-test file contains
   an independent re-implementation of the TASK.md rules (the oracle) and
   50–60 seeded randomised cases generated inside the test. The agent
   sees the rules and one worked example — never the held-out cases — so
   hardcoding sample outputs fails (proven by the `hardcoded_sample` mutant).
2. **Boundary pinning.** Each threshold is tested at, just below, and
   just above its edge (exactly-at-minimum-spend, order on the expiry
   date, discounted total landing exactly on the free-shipping threshold,
   payable at full-100 boundaries…), so off-by-one and strict-vs-inclusive
   comparison errors fail.
3. **Interaction tests.** Rules are tested in combination, not isolation:
   discount eligibility × cap × expiry; discount → shipping threshold →
   tax base; customer cap × stock × atomicity; token scoring × bonuses ×
   filters × tie-breaks.
4. **Behaviour, not strings.** Tests assert amounts, orderings, dicts and
   raised errors — never source-code text — so any correct implementation
   style passes.
5. **Mutant proof.** Each package ships 3 plausible wrong/shortcut
   implementations (ignores eligibility, taxes before discount, ignores
   the customer cap, alphabetical-only ranking, proportional earn…).
   Validation evidence names exactly which tests catch each mutant.
6. **Regression protection.** The 9 base-shopcore tests run against every
   variant; a solution that breaks existing cart/inventory/search
   behaviour fails even if the feature works.

## Sample packages and validation results

All results below are from `factory/validate.py --all` on this machine
(Python 3.12.3); full per-package evidence is in each package's
`VALIDATION.md` / `validation.json`.

| Package | Generated rules (seeded) | Feature tests | Starter | Reference | Mutants caught |
|---|---|---|---|---|---|
| discount-007 | BONUS15: 15% off clothing, min eligible INR 1999, expires 2026-12-06, cap INR 300 | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| discount-021 | MEGA30: 30% off electronics, min eligible INR 999, expires 2026-12-31, no cap | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| shipping_tax-001 | Tax UP 12% / DL 12% / MH 5%, free ≥ INR 1999, INR 49 + 30/item beyond 3, shipping taxed | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| shipping_tax-011 | Tax MH 5% / TN 12% / DL 28%, free ≥ INR 999, INR 99 + 10/item beyond 3, shipping not taxed | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| inventory-001 | Customer cap 5, partial reservation (sorted SKU order) | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| inventory-005 | Customer cap 8, atomic all-or-nothing | 10 | FAIL ✓ | PASS ✓ | 3/3 |
| search_ranking-009 | Exact 100 / prefix 50 / substring 25 / category 10, rating bonus +5 at ≥4.0, in-stock bonus 0 | 6 | FAIL ✓ | PASS ✓ | 3/3 |
| loyalty-014 | Earn 15 pts/full INR 100, 1 pt = INR 2, min redeem 50, cap 30% of subtotal | 9 | FAIL ✓ | PASS ✓ | 3/3 |

Every package: regression suite (9 tests) passes on starter, reference
and all mutants — the mutants are wrong about the *feature*, not about
the base, which is exactly what the feature tests are proven to detect.
Factory tests: 6/6 pass (determinism, cross-seed variation,
package completeness, Harbor sections, validator on a fresh package).

## Package anatomy

```
packages/<archetype>-<seed>/
  instruction.md        Harbor instruction (same text as TASK.md)
  TASK.md               requirements, rules, worked example, acceptance criteria
  task.toml             Harbor config (schema 1.4)
  task.json             factory metadata: parameters, example, mutants, anti-shortcut notes
  VERSION               starting repo version (1.0.0)
  environment/          Dockerfile + starter shopcore (agent's /app)
  solution/             solve.sh + reference feature.py (oracle solution)
  tests/                test_feature.py, test_regression.py, test.sh (verifier)
  starter/              base code with feature stub (raises NotImplementedError)
  reference/            base code + reference implementation
  mutants/<name>/       deliberately wrong feature.py + description
  VALIDATION.md         evidence table (generated by validate.py)
  validation.json       machine-readable evidence
```

## Harbor alignment

Verified against the official Harbor docs on 1 Dec 2026
(https://docs.harborframework.com/tasks/configuration):

- `task.toml` with `schema_version = "1.4"`, `[task]` (name in
  `org/name` format, version, description, keywords, authors),
  `[metadata]` (arbitrary author metadata — we record difficulty,
  category, archetype, base repo + version), `[agent] timeout_sec`,
  `[verifier] timeout_sec`, `[environment]` (network_mode, cpus,
  memory_mb, storage_mb, workdir). Environment config may live in
  `environment/` (Dockerfile) instead of task.toml — we ship both.
- Task layout `instruction.md` + `task.toml` + `environment/Dockerfile`
  + `solution/solve.sh` + `tests/test.sh` follows the Harbor
  create-task scaffold.

Mapping of factory concepts to Harbor: starter tree → `environment/`
(agent workspace), reference implementation → `solution/`, feature +
regression suites → `tests/` verifier, generated parameters →
`[metadata]` + `task.json`.

**Unverified / not claimed:** the packages have not been executed
inside the Harbor runner or a Docker build in this environment (no
Docker daemon used); `tests/test.sh` assumes Harbor mounts tests at
`/tests` and the workspace at `/app`, per the scaffold convention.
Reward-kit / judge-based verification is not used — verification is
plain `unittest`, which Harbor supports via `tests/test.sh`.

## Alignment to Track 1 judging criteria

- *Reusable pipeline* — `factory/generate.py` + `factory/validate.py`,
  deterministic per seed, 5 archetypes; any seed produces a new,
  fully validated package in seconds.
- *Sample task packages* — 8 validated samples across all 5 archetypes,
  including both branches of the binary rules (atomic/partial,
  tax-on-shipping on/off, capped/uncapped discount).
- *Validation evidence* — per-package `VALIDATION.md`/`validation.json`
  generated by running the tests, naming the exact tests that catch
  the starter and each mutant.
- *Live demo* — `./demo.sh <seed> <archetype>` generates and validates
  a brand-new package in front of the judges (~11 s measured).
- *Stand-out criteria* — implementations proven against requirements
  (oracle), tests proven to catch wrong behaviour (mutants), variation
  in behaviour/rules/interactions across seeds, meaningful variation
  over raw count (8 deep packages, not 100 shallow ones).

## Limitations (honest)

- The base repo is a compact stand-in for a "supplied working
  repository"; the pipeline's archetypes are written against
  shopcore's API. Pointing the factory at an arbitrary external repo
  would need new archetype templates for that repo's stack — the
  generation/validation architecture carries over unchanged.
- Rules are fully specified in each TASK.md (by design — the task must
  be clear and achievable). Anti-shortcut strength comes from held-out
  randomised cases and boundary/interaction coverage, not from hiding
  the specification.
- The oracle in each test file is an independent re-implementation of
  the same written rules; a misreading shared by oracle and reference
  would not be caught by these tests. Boundary cases were written
  directly from the rule text to minimise that risk.
- Validation runtime is ~10 s per package on this machine (subprocess
  per variant/suite); fine for judging, not optimised for bulk CI.

## Submission checklist (6 Dec 2026, dashboard cutoff 11:55 PM IST)

- [ ] Upload this `coding-task-factory/` folder (factory, base_repo,
      packages with VALIDATION.md evidence, demo.sh, README)
- [ ] Include the demo: run `./demo.sh 42 discount` live, or attach a
      screen recording of it
- [ ] Link the public GitHub repo once created (needs GitHub 2FA done)
- [ ] Submit via the Hack2Skill dashboard Submissions tab before
      11:55 PM IST (safer of the two stated cutoffs)
