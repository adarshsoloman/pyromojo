# Changelog

All notable changes to the `base64` native Mojo port will be documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and
[Semantic Versioning](https://semver.org/).

## [base64-v0.1.0] — 2026-12-18 (release candidate; not yet tagged or published)

Initial native Mojo implementation of the byte-oriented surface of CPython
3.12.3's `base64` module, verified against the exact CPython 3.12.3 oracle and
benchmarked on 200 workloads. This entry describes the prepared release
candidate; publication awaits explicit approval and no tag or GitHub Release
has been created.

### Added

- **Native Mojo package** (`libraries/base64/mojo/mojo_base64/`) with public
  exports in `__init__.mojo`: `b16encode`, `b16decode`, `b32encode`,
  `b32decode`, `b32hexencode`, `b32hexdecode`, `b64encode`, `b64decode`,
  `standard_b64encode`, `standard_b64decode`, `urlsafe_b64encode`,
  `urlsafe_b64decode`, `encodebytes`, `decodebytes`, `b85encode`,
  `b85decode`, `a85encode`, `a85decode`, plus `MAXLINESIZE = 76`,
  `MAXBINSIZE = 57`, and `MAX_OUTPUT_BYTES = 1073741824`.
- **Option structs:** `B64EncodeOptions`, `B64DecodeOptions`,
  `B32DecodeOptions`, `A85EncodeOptions`, `A85DecodeOptions` with
  default constructors and static builders as documented in
  [`docs/API_SCOPE.md`](docs/API_SCOPE.md).
- **Base16:** uppercase encoding; decoding with `casefold` and CPython's
  alphabet-before-odd-length validation ordering.
- **Base32/Base32hex:** RFC 4648 5-bit packing/padding, `casefold`, and
  standard-Base32 `map01` translation (applied before case folding and
  padding stripping, matching CPython ordering); Base32hex has no `map01`.
- **Base64:** standard and URL-safe alphabets, alternative two-byte
  alphabets (`altchars`), strict (`validate=True`) and permissive decoding,
  exact CPython 3.12.3 padding/ordering quirks (for example strict
  `YWJj====` accepted and `YQ===` rejected), and permissive whitespace/
  non-alphabet handling.
- **Multiline:** `encodebytes` (57-byte chunks, 76-column lines, trailing
  newline per chunk; empty input yields empty output) and `decodebytes`
  (permissive Base64).
- **Base85 (RFC 1924):** 4-byte/5-character groups, partial final groups,
  `pad`, overflow checks, and bad-character position diagnostics.
- **Ascii85:** zero shorthand `z`, space shorthand `y` with `foldspaces`,
  Adobe `<~ ~>` framing, `wrapcol` (including negative nonzero clamping),
  `pad`, `ignorechars` (including default whitespace set without form feed),
  partial-group decode, overflow detection, and sentinel flush.
- **Error contract:** Mojo `Error` with deterministic prefixes `alphabet:`,
  `padding:`, `length:`, `overflow:`, `value:`, `size:` (plus internal
  `buffer:` range helper), with normalized condition details verified against
  CPython behavior.
- **Safety:** checked size arithmetic, explicit bounds validation before
  indexing, and a 1 GiB output allocation guard (`MAX_OUTPUT_BYTES`) applied
  before allocation; no unsafe pointer operations or Python FFI dependencies.
- **Tests and differential harness:** 7 native Mojo test executables (24
  tests), 46 pytest compatibility/harness tests, 4,125 deterministic golden
  vectors generated from exact CPython 3.12.3, and a framed Mojo CLI with an
  independent CPython 3.12.3 oracle runner.
- **Benchmarks:** 200 deterministic workloads (16 B–8 MiB, all families,
  patterns, and options), exact byte-for-byte correctness validation before
  timing, baseline/optimized/experiment result documents, generated tables,
  and a process-level peak RSS probe under `benchmarks/results/`.
- **Documentation:** README (installation/usage, API, limitations), Stage 1–5
  design/review/performance documents, this changelog, release notes, release
  checklist, and GitHub release draft.

### Compatibility

- **Reference:** CPython 3.12.3 at `/usr/bin/python3.12` (PSF-2.0), with its
  `binascii` dependency, used only for behavioral/differential comparison and
  never as a runtime dependency.
- **Verified:** all supported public functions in
  [`docs/COMPATIBILITY_MATRIX.md`](docs/COMPATIBILITY_MATRIX.md) and
  [`docs/COMPATIBILITY_SIGNOFF.md`](docs/COMPATIBILITY_SIGNOFF.md), including
  exact output bytes, accept/reject behavior, error category, and normalized
  condition detail across deterministic golden, randomized, boundary, and
  adversarial campaigns. One genuine Base32 `map01` ordering defect was found
  and fixed in Stage 3 with all-256-`map01`-byte regression coverage.
- **Intentional deviations:** `Span[UInt8, _]` input and owned `List[UInt8]`
  output (no Python runtime, buffer protocol, or `str` coercion); Mojo error
  categories/messages instead of Python exception classes/messages; controlled
  `value:` errors for invalid `altchars`/`map01` lengths instead of
  `AssertionError`; 1 GiB output guard; optional `validate: Bool = False`
  extension on `standard_b64decode`/`urlsafe_b64decode` (default matches
  CPython); `A85DecodeOptions` uses a 256-bit ignore mask rather than an owned
  list. See `docs/COMPATIBILITY_MATRIX.md` and `docs/API_SCOPE.md`.
- **Deferred/excluded in v0.1.0:** legacy file-object `encode(input, output)` /
  `decode(input, output)`, `python -m base64` CLI, public `*_into` APIs,
  streaming encoder/decoder classes, SIMD paths, and Python dynamic/buffer
  protocol inputs.

### Performance

- **Measured on 200 deterministic workloads** against CPython 3.12.3, with
  200/200 exact correctness matches for both baseline and final scalar
  implementation before timing (details in
  [`docs/PERFORMANCE_REPORT.md`](docs/PERFORMANCE_REPORT.md)):
  - Overall median speedup **1.43×**; Mojo faster on **132/200** workloads
    (baseline: 1.39×, 112/200).
  - Per-codec final median speedups: Base16 **1.65×**, Base32 **1.43×**,
    Base32hex **2.29×**, Base64 **0.67×**, multiline **1.30×**, Base85
    **9.28×**, Ascii85 **19.77×**.
  - Scalar optimization experiments (preserving all compatibility behavior):
    Base64 decode fast path **6.18×** at 1 MiB (0.10×→0.63× CPython), Base16
    decode **3.29×** (0.48×→1.65× CPython), `decodebytes` **3.63×**,
    `encodebytes` **1.60×** at 1 MiB / **1.64×** at 8 MiB, Base64 encode
    **1.27×** at 1 MiB.
  - CPython's C `binascii` paths remain faster on large Base64 encode/decode,
    Base16 encode, and `decodebytes` (roughly 0.31×–0.66× on those workloads).
  - Process-level peak RSS for one full timing-driver run: Mojo **167,028 KiB**
    (~163.1 MiB) vs CPython **524,788 KiB** (~512.5 MiB).
- Performance is workload- and environment-dependent; no universal speedup is
  claimed. Results were recorded on one Linux x86-64 host with Mojo 1.2.0 and
  CPython 3.12.3; the report documents host-variation and sampling limitations.

### Testing

- **Golden vectors:** 4,125 deterministic cases generated from exact CPython
  3.12.3 (`3,502` expected successes, `623` expected rejections);
  `/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py
  --check` reports `golden vectors: 4125 cases, drift check clean`.
- **Stage 3 differential campaign:** 60,000 valid + 60,000 malformed seeded
  randomized cases across six families (120,000 total), 608 boundary-length
  cases, 256 KiB large-payload cases, round-trip/metamorphic properties,
  adversarial/CLI-frame safety tests, and all-256-`map01` regression cases.
- **Current release-gate run:** `scripts/run_library_tests.py base64` passes:
  golden drift clean, **46 pytest tests passed**, **24 native Mojo tests
  passed** (7 executables), `base64: all tests passed`.
- **Benchmark validation:** baseline and optimized result documents each cover
  200 workloads; `validate_results.py` reports `ok: 200 workloads, 7 codecs,
  3 runs`, with valid `memory.json`; no result file was overwritten or
  regenerated for release preparation.
- **Static checks:** Ruff check/format clean, Python compileall clean, Markdown
  local-link validation clean, whitespace clean, `git diff --check` clean.
- **Toolchain:** Mojo **1.2.0 (`2016d0cd`)** via
  `.pixi/envs/default/bin/mojo` with
  `MODULAR_HOME=$PWD/.pixi/envs/default/share/max`; CPython **3.12.3** at
  `/usr/bin/python3.12` for oracle/vectors; Python **3.13.14** at
  `.venv/bin/python` for pytest/orchestration only; Ruff **0.17.4**.

### Known limitations

- No SIMD/SWAR implementation in v0.1.0; scalar fast paths with original
  scalar fallbacks are the implementation. Remaining candidates: Base32/
  Base32hex decode absolute throughput, Base64 encode beyond the scalar fast
  path, Base16 encode, and Ascii85 allocation/buffer hypotheses.
- Large Base64 encode/decode, Base16 encode, and `decodebytes` remain slower
  than CPython's C `binascii` on the recorded workloads (worst final speedup
  0.31×); Base64/Base16 C paths are not matched by the scalar Mojo paths.
- Per-workload memory allocation counts are not instrumented; peak RSS is
  process-level for the full benchmark dataset only.
- Benchmark host is an unpinned laptop; per-run median variability and 8 MiB
  CPython variance are documented in the performance report.
- `pixi` CLI is unavailable in this environment; `libraries/base64/pixi.toml`
  exists but no `pixi.lock` is committed and no Pixi solve/install/task
  validation is claimed. Full repository `scripts/run_all_tests.py` validation
  is therefore unavailable; library-level gates were executed directly with
  the pinned toolchain.
- Legacy file-object APIs, CLI, public `*_into`, streaming classes, SIMD, and
  Python buffer/str input types are deferred or excluded as documented in
  `docs/API_SCOPE.md` and `docs/COMPATIBILITY_MATRIX.md`.
- No standalone packaged distribution artifact (wheel/Conda/`.mojopkg`) exists;
  this is a source release candidate inside the PyroMojo monorepo.
- Root README catalog/license integration was completed in Stage 6; no
  publication action (commit, push, tag, GitHub Release) has been performed.
