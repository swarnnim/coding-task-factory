# Coding Task Factory — Innodata AI Hackathon, Track 1

**Tests that AI models can't shortcut.** A deterministic, zero-cost
pipeline that turns a real open-source repository into realistic
feature-development tasks for evaluating AI coding systems — each
package ships with a self-contained specification, a reference
implementation, boundary + held-out oracle tests, deliberately wrong
"mutant" implementations, and machine-generated validation evidence
proving the tests catch missing and shortcut behaviour.

- Author: **Swarnnim Agnihotri** (team Sam10, solo) · Track 1: Coding Task Factory
- Designated repository: **pallets/click**, release tag **8.5.1**,
  base commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
  (recorded as `base_commit` in every `task.toml`)
- Package format: Harbor task layout, `task.toml` schema 1.4,
  targeting **Harbor v0.25.x** (`harbor_version = "0.25.0"` in metadata)
- Generation: deterministic Python, seeded rule variation, **no LLM
  calls at generation time** (see `TECHNICAL.md`)
- Licence: MIT (see `LICENSE`)

## Judge in 3 minutes

```bash
# 1. Generate all 6 click packages (deterministic, seconds)
python3 click_factory/generate.py --all

# 2. Validate them: baseline must FAIL, reference must PASS,
#    upstream click suite must PASS, mutants must FAIL
python3 click_factory/validate.py --all

# 3. Read the evidence
cat click_packages/VALIDATION_SUMMARY.md
cat click_packages/duration-005/VALIDATION.md
```

Expected: `6 package(s) validated: ALL OK` (9/9 expectations each).
Validation creates a local venv with pinned `pytest==8.3.4` on first
run; the full run takes a few minutes, mostly the upstream click
suite (2,434 tests) executed once per package.

## The click pipeline

```
 click_factory/base/click-8.5.1/     click_factory/archetypes.py
 (entire click tree @ cf19179e…)  ──►  6 archetypes × seeded rules
                                        │
                                        ▼
                          click_factory/generate.py (deterministic)
                                        │
        ┌───────────────────────────────┼───────────────────────────────┐
        ▼                               ▼                               ▼
  instruction.md  task.toml      environment/ (Dockerfile +        tests/
  task.json                      full click tree at /app)          feature tests:
                                 solution/solve.sh (reference)     boundaries +
                                 mutants/ (2 wrong variants)       held-out oracle
                                        │
                                        ▼
                          click_factory/validate.py
              baseline FAILS · reference PASSES · upstream suite
              (2,434 tests) PASSES · mutants FAIL  →  VALIDATION.md
```

### Generated packages

| Package | Feature the agent must build (new `src/click/_taskfeat.py`) | Seeded rules (this package) | Test fns | Boundary fns |
|---|---|---|---|---|
| `envvar-007` | `resolve_envvar` — env-var resolution with prefix/case/fallback rules | preserve case, empty = missing, joiner `-`, prefix first | 14 | 10 |
| `optsummary-011` | `summarize_options` — help-output option ordering | declaration order, no required grouping, hidden excluded, marker `(required)` | 14 | 10 |
| `progress-003` | `format_progress` — progress-bar text formatter | `█`/`░`, 0 decimals, out-of-range = error, percent before, `()` brackets, width 10 | 16 | 11 |
| `choice-021` | `resolve_choice` — choice + alias resolver | case-sensitive, no prefix matching, choice beats alias | 15 | 11 |
| `duration-005` | `parse_duration` — strict duration parser | h/m/s only, compound allowed, no whitespace, fractions allowed, descending order required, case-sensitive units | 17 | 16 |
| `table-009` | `align_columns` — terminal table aligner | padding 2, center default, no header separator, no max width, marker `…` | 15 | 11 |

Totals: **91 feature test functions**, **69 boundary/edge/error
functions**, **40 held-out randomised oracle cases per package**,
**12/12 mutants caught**. Every feature is a novel helper that does
not exist in click 8.5.1, implemented as a new module so upstream
behaviour is untouched — and the full upstream suite
(**2,434 passed, 24 skipped, 1 xfailed**) passes after each reference
implementation is applied. Per-package evidence:
`click_packages/<name>/VALIDATION.md` + `validation.json`;
aggregate: `click_packages/VALIDATION_SUMMARY.md`.

### Seeded variation is meaningful, not renaming

Each archetype's rules are selected by seed (case modes, orderings,
clamp-vs-error, unit sets, alignment defaults…). The validator proves
variation: `VALIDATION_SUMMARY.md` shows two seeds per archetype
producing different rule sets. Generate a fresh variant any time:

```bash
python3 click_factory/generate.py --archetype duration --seed 42 \
    --out click_packages/duration-042
python3 click_factory/validate.py click_packages/duration-042
```

### Why the tests can't be shortcut

1. **Held-out randomised oracle cases.** Each feature suite contains
   an independently written oracle of the instruction's rules and 40
   seeded randomised cases. In Harbor, `tests/` reaches the verifier
   only at grading time, so hardcoding the instruction's examples
   fails — proven by each package's `hardcoded_sample` mutant.
2. **Boundary pinning.** Rounding half-up at exactly .5, empty-string
   env values, ambiguous prefixes, duplicate units, ragged tables —
   each rule is tested at, below and above its edge.
3. **Partial-rule mutants.** The second mutant per package implements
   plausible-but-wrong rules (opposite ordering/case/precedence,
   floor instead of round-half-up, lenient parsing, left-align
   everything). Validation names how many tests catch each mutant.
4. **Regression protection.** The entire upstream click suite
   (2,434 tests) must pass with the reference applied; a solution
   that breaks click fails even if the feature works.
5. **Behaviour, not strings.** Tests assert return values and raised
   errors, never source text — any correct implementation style
   passes.

### Package anatomy

```
click_packages/<archetype>-<seed>/
  instruction.md        self-contained feature spec (no test internals)
  task.toml             Harbor config: base_commit, repository,
                        harbor_version, seeded rule parameters
  task.json             factory manifest (params, mutants, counts)
  environment/
    Dockerfile          python:3.12-slim; COPYs the entire click tree
                        to /app; installs pinned pytest at build time;
                        click is NOT pip-installed (PYTHONPATH=/app/src,
                        so agent edits take effect); offline at eval
    click-8.5.1/        entire starter repo pinned at base_commit
  solution/
    solve.sh            idempotent reference installer
    _taskfeat.py        reference implementation
  tests/
    test.sh             runs pytest, writes CTRF JSON + Harbor reward,
                        exit 0 pass / 1 fail
    test_<archetype>.py feature tests (boundaries + oracle)
  reference/            reference implementation (evidence copy)
  mutants/<name>/       wrong implementation + description
  VALIDATION.md         machine-generated evidence
  validation.json       machine-readable evidence
```

### Harbor execution (judge host)

Docker is not available on the generation VM, so Harbor execution is
validated here by structure + local simulation (see below). On a
Docker host with Harbor v0.25.x:

```bash
pip install "harbor @ git+https://github.com/harbor-framework/harbor.git@v0.25.0"
harbor lint click_packages/duration-005
harbor run -p click_packages/duration-005 -a oracle      # expect reward 1
harbor run -p click_packages/duration-005 -a nop         # expect reward 0
harbor run -p click_packages/duration-005 -a <your-agent>
```

Verified locally with Harbor 0.25.0 installed in a venv:
`harbor lint` reports **no findings** on all 6 packages, and
Harbor's own `TaskConfig` parser accepts every `task.toml`
(separate verifier mode; `artifacts = ["/app/src/click"]` carries
the agent's package tree into the verifier container). The verifier
script was also executed directly in a simulated container layout:
baseline → exit 1, reward 0; after `solve.sh` → exit 0, reward 1,
CTRF JSON written with 16/16 tests passed.

**Honest caveat:** the packages have not been executed inside the
Harbor runner or a Docker build in this environment (no Docker
binary on the VM). What is proven: Harbor config validity (lint +
parser), package structure, and the full behavioural matrix
(baseline/reference/mutants/upstream) in a faithful local simulation
of the image layout (same pinned pytest, same PYTHONPATH, same
dist-info stub the Dockerfile creates).

## Secondary evidence: the shopcore factory

The same generation/validation architecture was first proven on a
compact in-repo codebase (`shopcore` v1.0.0 in `base_repo/`):
5 archetypes, 8 validated packages, 75 feature tests, 470 randomised
oracle cases, 24/24 mutants caught, plus a dataset manifest
(`DATASET.md` + `dataset.jsonl`) with parameter-hash dedup and
FAIL_TO_PASS / PASS_TO_PASS curation. It is retained as secondary
evidence that the pipeline generalises across codebases; the click
set above is the designated-repository submission.

```bash
./demo.sh 777 shipping_tax                 # fresh shopcore package + validation
python3 factory/validate.py --all          # 8 packages, 10/10 expectations each
python3 -m unittest discover -s tests -v   # factory tests (9/9)
python3 factory/manifest.py                # rebuild DATASET.md + dataset.jsonl
```

## Fit for Innodata

Innodata supplies training data, RL environments and model
evaluations to AI labs. Coding Task Factory is the supply pipeline
for the coding-evaluation slice: marginal cost per validated task is
seconds of deterministic compute with no paid APIs; every task ships
FAIL_TO_PASS / PASS_TO_PASS evidence, mutant-catching proof,
difficulty/discrimination metrics and a versioned manifest, ready
for expert review and Harbor-based agent evaluation. Pointing the
factory at a new repository means writing archetype templates for
that codebase's surface — the generation, validation and evidence
architecture carries over unchanged, as the shopcore → click move
demonstrates.

## Limitations (honest)

- Features are new helper modules in the click package rather than
  modifications to click's core APIs; this keeps the upstream suite
  green by construction while still requiring real rule
  implementation. Archetypes that patch existing modules are a
  natural extension.
- Rules are fully specified in each `instruction.md` by design (the
  task must be clear and achievable). Anti-shortcut strength comes
  from held-out randomised cases and boundary/interaction coverage,
  not from hiding the specification. Published showcase seeds are
  burned by design; production evaluation rotates held-out seeds
  and keeps tests private.
- The oracle in each test file is a separately written
  re-implementation of the same written rules; a misreading shared
  by oracle and reference would not be caught. Boundary cases were
  written directly from the rule text to minimise that risk.
- Harbor/Docker execution is validated by lint, config parsing and
  local simulation, not by a live Harbor run (no Docker on the
  generation VM) — judge-host commands are given above.
- Validation takes a few minutes for all 6 packages, dominated by
  the 2,434-test upstream suite run per package.

## Submission

- Track 1: Coding Task Factory · Team Sam10 (solo) — Swarnnim Agnihotri
- Repository: https://github.com/swarnnim/coding-task-factory
- Demo video: https://youtu.be/YtUxxZ_e5yo
- Tools/models declaration: `TECHNICAL.md`
- Licence: MIT
- Prototype submission deadline: 6 Dec 2026, 11:55 PM IST (dashboard cutoff)
