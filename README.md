# Coding Task Factory — Innodata AI Hackathon, Track 1

**Tests that AI models can't shortcut.** A reusable pipeline that turns a
working codebase into realistic feature-development tasks for evaluating
AI coding systems — each package ships with clear requirements, a
reference implementation, feature + regression tests, deliberately wrong
"mutant" implementations, and machine-generated validation evidence
proving the tests actually catch missing and incorrect behaviour.

- Author: **Swarnnim Agnihotri** (team Sam10, solo) · Track 1: Coding Task Factory
- Base repository: `shopcore` v1.0.0 (in `base_repo/`)
- Stack: Python standard library only — zero cost, no dependencies
  (evidence generated on Python 3.12.3)
- Package format: Harbor task layout (see *Harbor alignment* below)
- Licence: MIT (see `LICENSE`)

## Judge in 3 minutes

No bash, Docker, or network needed — just Python 3:

```bash
# 1. Generate a brand-new task package (any seed / archetype)
python3 factory/generate.py --archetype shipping_tax --seed 777 --out packages/demo-shipping_tax-777

# 2. Validate it: starter must FAIL, reference must PASS, mutants must FAIL
python3 factory/validate.py packages/demo-shipping_tax-777

# 3. Read the evidence it just wrote
#    packages/demo-shipping_tax-777/VALIDATION.md

# Full checks (all 8 samples ≈ 110 s; factory test suite ≈ 22 s)
python3 factory/validate.py --all
python3 -m unittest discover -s tests -v
```

On Linux/macOS, `./demo.sh 777 shipping_tax` does steps 1–3 in one go
(≈10–20 s). Expected result everywhere: `ALL EXPECTATIONS MET` /
`8 package(s) validated: ALL OK`.

## Quick start

```bash
# Live demo: generate a FRESH package (new seed) and validate it end-to-end
./demo.sh                # seed 42, discount archetype
./demo.sh 99 shipping_tax

# Generate one package / all sample packages
python3 factory/generate.py --archetype discount --seed 7 --out packages/discount-007
python3 factory/generate.py --all-samples

# Validate one package / all packages (writes VALIDATION.md + validation.json)
python3 factory/validate.py packages/discount-007
python3 factory/validate.py --all          # skips demo-* leftovers; --include-demo to include them

# Rebuild the dataset manifest (DATASET.md + dataset.jsonl)
python3 factory/manifest.py

# Factory's own tests (determinism, variation, completeness, Harbor reward, safety)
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
              starter FAILS feature · reference PASSES all ·
              mutants FAIL feature and PASS regression
                                        │
                                        ▼
                    VALIDATION.md + validation.json (evidence)
                                        │
                                        ▼
                          factory/manifest.py
                    DATASET.md + dataset.jsonl (curation:
                    parameter-hash dedup, F2P/P2P, discrimination)
```

### The five archetypes (meaningful rule variation, not renaming)

| Archetype | Feature the agent must build | Rules that vary by seed | Distinct rule sets |
|---|---|---|---|
| `discount` | Discount code with eligibility | code, % off, eligible category, minimum eligible spend, expiry date, discount cap (or none) | 1,600 (9,600 with code-word variants) |
| `shipping_tax` | Checkout totals | regional tax rates, free-shipping threshold, flat + per-item shipping, items included, whether shipping is taxed — all interacting with an already-applied discount | 207,360 |
| `inventory` | Stock reservation | per-customer cap, atomic all-or-nothing vs partial reservation with deterministic SKU-order allocation | 8 |
| `search_ranking` | Ranked product search | exact/prefix/substring/category points, rating threshold + bonus, in-stock bonus, filters, tie-breaks | 288 |
| `loyalty` | Loyalty points | earn rate per full INR 100, point value, minimum redemption, max redemption % of subtotal | 54 |

Total: ≈209,000 distinct rule sets. The space is uneven by design —
`shipping_tax` is deep, `inventory` is deliberately small — so the
dataset manifest deduplicates by parameter hash (see `DATASET.md`).

### Why the tests can't be shortcut

1. **Held-out randomised oracle cases.** Every feature-test file contains
   a separately written re-implementation of the TASK.md rules (the
   oracle) and 50–60 seeded randomised cases generated inside the test.
   The cases are held out from the instruction and from the agent's
   workspace during a trial — in Harbor, `tests/` arrives only at
   verify time — so hardcoding sample outputs fails (proven by the
   `hardcoded_sample` mutant). Seeds published in this showcase
   repository are burned by design; production evaluation rotates
   held-out seeds and keeps tests private (see `DATASET.md`).
2. **Boundary pinning.** Each threshold is tested at, just below, and
   just above its edge (exactly-at-minimum-spend, order on the expiry
   date, discounted total landing exactly on the free-shipping
   threshold, payable at full-100 boundaries…), so off-by-one and
   strict-vs-inclusive comparison errors fail.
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
   Validation evidence names exactly which tests catch each mutant, and
   the validator enforces that mutants still pass the regression suite —
   they are wrong about the *feature*, not about the base.
6. **Regression protection.** The 9 base-shopcore tests run against every
   variant; a solution that breaks existing cart/inventory/search
   behaviour fails even if the feature works.

In SWE-bench terms: the feature tests are **FAIL_TO_PASS** (fail on the
starter, pass on the reference) and the regression tests are
**PASS_TO_PASS**. Each package's `VALIDATION.md` reports both counts
plus **discrimination** — the number of tests catching the weakest
mutant, i.e. how many tests stand between the easiest shortcut and a
pass.

## Sample packages and validation results

All results below are from `factory/validate.py --all` on this machine
(Python 3.12.3); full per-package evidence is in each package's
`VALIDATION.md` / `validation.json`. Every package meets **10/10
validation expectations** (starter fails feature, reference passes all,
each mutant fails feature and passes regression).

| Package | Generated rules (seeded) | Feature tests | Starter | Reference | Mutants caught | Discrimination |
|---|---|---|---|---|---|---|
| discount-007 | BONUS15: 15% off clothing, min eligible INR 1999, expires 2026-12-06, cap INR 300 | 10 | FAIL ✓ | PASS ✓ | 3/3 | 2 |
| discount-021 | MEGA30: 30% off electronics, min eligible INR 999, expires 2026-12-31, no cap | 10 | FAIL ✓ | PASS ✓ | 3/3 | 3 |
| shipping_tax-001 | Tax UP 12% / DL 12% / MH 5%, free ≥ INR 1999, INR 49 + 30/item beyond 3, shipping taxed | 10 | FAIL ✓ | PASS ✓ | 3/3 | 3 |
| shipping_tax-011 | Tax MH 5% / TN 12% / DL 28%, free ≥ INR 999, INR 99 + 10/item beyond 3, shipping not taxed | 10 | FAIL ✓ | PASS ✓ | 3/3 | 2 |
| inventory-001 | Customer cap 5, partial reservation (sorted SKU order) | 10 | FAIL ✓ | PASS ✓ | 3/3 | 3 |
| inventory-005 | Customer cap 8, atomic all-or-nothing | 10 | FAIL ✓ | PASS ✓ | 3/3 | 4 |
| search_ranking-009 | Exact 100 / prefix 50 / substring 25 / category 10, rating bonus +5 at ≥4.0, in-stock bonus 0 | 6 | FAIL ✓ | PASS ✓ | 3/3 | 2 |
| loyalty-014 | Earn 15 pts/full INR 100, 1 pt = INR 2, min redeem 50, cap 30% of subtotal | 9 | FAIL ✓ | PASS ✓ | 3/3 | 2 |

Totals: **75 feature test methods**, **470 seeded randomised oracle
cases**, **24/24 mutants caught**, 9 regression tests passing on every
variant in every package. Factory tests: **9/9 pass** (determinism,
cross-seed variation, package completeness, Harbor sections + reward
contract, validator expectations incl. mutant-regression enforcement,
overwrite safety). Timings on this machine: single-package demo
≈10–20 s; validating all 8 samples ≈110 s; factory test suite ≈22 s.

## Dataset manifest

`DATASET.md` + `dataset.jsonl` (repo root) version the task set:
per-task parameter hash (dedup key), difficulty, test/oracle counts,
mutants caught, FAIL_TO_PASS / PASS_TO_PASS, and discrimination, plus
the curation policy (dedup, seed-rotation decontamination, versioning,
expert review). Regenerate with `python3 factory/manifest.py` after
any validation run.

## Package anatomy

```
packages/<archetype>-<seed>/
  instruction.md        Harbor instruction (same text as TASK.md)
  TASK.md               requirements, rules, worked examples, acceptance criteria
  task.toml             Harbor config (schema 1.4)
  task.json             factory metadata: parameters, examples, mutants, anti-shortcut notes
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
  `[verifier] timeout_sec` + `environment_mode = "shared"`,
  `[environment]` (network_mode, cpus, memory_mb, storage_mb, workdir).
  Environment config may live in `environment/` (Dockerfile) instead of
  task.toml — we ship both.
- Task layout `instruction.md` + `task.toml` + `environment/Dockerfile`
  + `solution/solve.sh` + `tests/test.sh` follows the Harbor
  create-task scaffold.
- **Reward contract:** `tests/test.sh` runs the feature and regression
  suites separately and always writes the Harbor reward —
  `/logs/verifier/reward.txt` (1 only if both suites pass) plus a
  `reward.json` breakdown — and exits 0 so the trial is graded, not
  errored. Verified by local simulation of the verifier script:
  starter (no-op agent) → reward 0 (`{"reward": 0, "feature": 0,
  "regression": 1}`); reference installed via `solve.sh` logic
  (oracle) → reward 1 (`{"reward": 1, "feature": 1, "regression": 1}`).

Mapping of factory concepts to Harbor: starter tree → `environment/`
(agent workspace), reference implementation → `solution/`, feature +
regression suites → `tests/` verifier, generated parameters →
`[metadata]` + `task.json`.

**Unverified / not claimed:** the packages have not been executed
inside the Harbor runner or a Docker build in this environment (no
Docker daemon used); the reward contract above was verified by running
the generated `test.sh` locally with Harbor's paths simulated.
`tests/test.sh` assumes Harbor mounts tests at `/tests` and the
workspace at `/app`, per the scaffold convention. Reward-kit /
judge-based verification is not used — verification is plain
`unittest` via `tests/test.sh`.

## Fit for Innodata

Innodata supplies training data, RL environments, and model
evaluations to AI labs. Coding Task Factory is the supply pipeline for
the coding-evaluation slice:

- **Supply economics:** marginal cost per validated task is seconds of
  standard-library compute — no paid APIs, no credits, no human
  authoring per task.
- **Proof, not promises:** every task ships FAIL_TO_PASS /
  PASS_TO_PASS evidence and mutant-catching proof before it enters a
  dataset — the quality gate an eval-data supplier needs before
  selling tasks to a frontier lab.
- **Curation:** versioned dataset manifest with parameter-hash dedup,
  difficulty/discrimination metrics, and a seed-rotation
  decontamination policy (published showcase seeds are burned;
  production draws fresh held-out seeds and keeps tests private).
- **Expert review:** mutants with named catching tests let human
  reviewers audit shortcut-resistance without running anything.

## Alignment to Track 1 judging criteria

- *Reusable pipeline* — `factory/generate.py` + `factory/validate.py`
  + `factory/manifest.py`, deterministic per seed, 5 archetypes; any
  seed produces a new, fully validated package in seconds.
- *Sample task packages* — 8 validated samples across all 5 archetypes,
  including both branches of the binary rules (atomic/partial,
  tax-on-shipping on/off, capped/uncapped discount).
- *Validation evidence* — per-package `VALIDATION.md`/`validation.json`
  generated by running the tests, naming the exact tests that catch
  the starter and each mutant, with 10/10 expectations enforced.
- *Live demo* — `./demo.sh <seed> <archetype>` generates and validates
  a brand-new package in front of the judges (≈10–20 s).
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
- The oracle in each test file is a separately written re-implementation
  of the same written rules; a misreading shared by oracle and reference
  would not be caught by these tests. Boundary cases were written
  directly from the rule text to minimise that risk.
- Rule-space depth is uneven (see the archetype table): `inventory`
  has only 8 distinct rule sets, so seed choice matters there — the
  manifest's parameter-hash dedup keeps evaluation sets honest.
- Validation runtime is ~10–20 s per package on this machine
  (subprocess per variant/suite); fine for judging, not optimised for
  bulk CI.

## Submission

- Track 1: Coding Task Factory · Team Sam10 (solo) — Swarnnim Agnihotri
- Repository: https://github.com/swarnnim/coding-task-factory
- Licence: MIT
- Prototype submission deadline: 6 Dec 2026, 11:55 PM IST (dashboard cutoff)
