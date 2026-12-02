# Technical declaration — tools and models used

This file declares, honestly and completely, what was used to build
this submission.

## Generation runtime (what produces the task packages)

- **Deterministic Python only.** Both pipelines (`factory/` for the
  shopcore evidence set and `click_factory/` for the pallets/click
  set) are plain Python programs. Package generation is seeded
  template instantiation: `random.Random(seed)` selects rule
  parameters, and parameterized templates emit the instruction,
  reference implementation, tests and mutants.
- **No LLM is called at generation time.** There are no model API
  calls, no network calls and no paid services anywhere in the
  generation or validation path. The same seed always produces the
  same package, byte for byte.
- Validation runs the generated tests with `pytest` (click set) /
  `unittest` (shopcore set) against the reference, the unmodified
  baseline and the mutants, and writes the evidence files from the
  actual test output.

## Development-time assistance

- The archetype templates, pipeline code and documentation in this
  repository were authored by Swarnnim Agnihotri with AI assistance
  from **Muse Spark via Muse** (Meta's personal AI agent),
  used as a development tool for writing and reviewing code, tests
  and prose. All generated artifacts were verified by running the
  test suites; no AI output was shipped unverified.
- The demo video narration was produced with the Kokoro text-to-speech
  model (local, open weights) as part of the video production
  toolchain. It plays no role in task generation.

## Runtime dependencies

- click packages: Python 3.12, `pytest` (installed in the task image
  at build time). The click source tree is vendored at tag 8.5.1,
  commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
- shopcore packages: Python 3.12 standard library only.
- Harbor: packages follow the Harbor task layout and `task.toml`
  schema 1.4, targeting Harbor v0.25.x. Harbor itself is not a
  generation dependency; it is the evaluation runner the packages
  are built for.

## Cost

Zero. No paid APIs, subscriptions, credits or card-required services
were used at any stage.
