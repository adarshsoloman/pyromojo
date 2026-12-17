# Phase 1 report: native Mojo `struct` port feasibility and blueprint

## 1. Executive summary

A native Mojo 1.2.0 port of CPython 3.12.3's `struct` is **feasible** for a
carefully scoped v0.1.0.

The recommended API is a **hybrid**:

1. A statically typed, ownership-safe core: `BinaryWriter`, `BinaryReader`,
   and `read_*_at` / `write_*_at` free functions using explicit `Endian`,
   owned `List[UInt8]` buffers, borrowed `Span` views, and mandatory explicit
   bounds checks.
2. A CPython-compatible format layer: `StructFormat`, `FieldSpec`,
   `StructValue`, `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`,
   and eager `iter_unpack`, supporting explicit standard byte orders
   (`=`, `<`, `>`, `!`) and standard format characters
   `x c b B ? h H i I l L q Q e f d s p`.

Native `@` alignment/unprefixed formats and native `n`/`N`/`P` pointer-sized
fields are deliberately **deferred** and must be rejected explicitly in
v0.1.0 rather than approximated. `e` (binary16) is gated on exact CPython
float-parity tests; it should be deferred if parity cannot be established.

No production code, tests, benchmarks, Pixi workspace, commits, or tags were
created in Phase 1.

## 2. Major findings

### CPython reference (verified against `/usr/bin/python3.12`, 3.12.3)

- Host C ABI: `long = 8` native on this x86-64 Linux host; standard modes
  (`= < > !`) use `l`/`L` = 4. `n`/`N`/`P` are native-only (8 bytes on host)
  and rejected in standard modes (`bad char in struct format`).
- Native `@` alignment inserts padding before items (including zero-count
  items), does not add trailing padding (`@llh` = 18, `@llh0l` = 24,
  `@llh0i` = 20, `@bh` = 4, `@bi` = 8, `@bq` = 16, `@hl` = 16). Standard
  modes have no padding (`<bh` = 3).
- Prefixes are only recognized as the first character; whitespace is ignored
  between items but not before a prefix or inside a repeat count. Formats can
  be `str` or ASCII `bytes`; empty format has size 0.
- Integer packing enforces exact signed/unsigned ranges with `struct.error`,
  never wrapping. Booleans pack truthiness and unpack any nonzero byte as
  `True`.
- Floats use IEEE binary16/32/64, preserve signed zero and support inf/NaN;
  half overflow at ≥65520 raises `OverflowError` (65519 → `0x7bff`). CPython
  does not preserve arbitrary NaN payloads through pack/unpack in general.
- `s` truncates/zero-pads to count and unpacks the full field; `p` stores a
  length byte clamped to `min(255, count-1)`, `pack("p", b"ab") == b"\x00"`,
  and `unpack("0p", b"")` raises `SystemError` (a CPython 3.12.3 defect).
- `unpack` requires exact buffer length; `unpack_from` allows extra bytes;
  `pack_into` needs a writable buffer; `iter_unpack` requires nonzero struct
  size and a length multiple of the struct size.
- Negative offsets follow a narrow CPython rule (`offset + size <= 0` allowed,
  then `offset += len(buffer)`), not ordinary negative indexing.
- `Struct` compares by identity; module-level functions use a compiled-format
  cache capped at 100 entries (`_clearcache()`).

### Mojo 1.2.0 capabilities (compiler/execution verified)

- Pinned toolchain `.pixi/envs/default/bin/mojo` reports `Mojo 1.2.0
  (2016d0cd)`; system `mojo` 1.0.0 was not used. Pixi CLI is unavailable; no
  Pixi solve/install/lock validation was claimed.
- Verified: `Int8/16/32/64`, `UInt8/16/32/64`, `Float16/32/64`;
  `size_of`/`align_of`; `Endian`, `to_endian`/`from_endian`, `byte_swap`;
  `to_bits`/`from_bits`/`bitcast`; `List[UInt8]` and `Span[UInt8, _]` /
  `Span[mut=True, UInt8, _]` with mutable writes, slicing, `resize`, `copy`;
  `String.as_bytes()`.
- Restrictions: `as_bytes`/`from_bytes` are integral-only and `from_bytes`
  requires a compile-time-sized `Array[UInt8, N]` (a runtime `Span` fails);
  floats have no `as_bytes`; runtime narrowing casts wrap; OOB `List`/`Span`
  indexing aborts the process (exit 1), so explicit bounds checks are
  mandatory; a struct field `var buf: Span[UInt8, _]` fails to compile, so
  borrowed-span storage is not assumed.
- Float overflow conversion is not CPython-like: `Float16(65520)` silently
  yields infinity; `Float32(3.5e38)` produced NaN bits `0x7f83a7c6` while
  `Float32(1e40)` produced infinity bits `0x7f800000`. Explicit validation and
  differential tests are mandatory.
- Mojo 1.2.0 syntax: use `def` (not `fn`), `var` declarations, `out self` for
  constructors, and the existing repository `var data: List[UInt8]` ownership
  pattern for moving lists into structs.

### Ecosystem

- The Mojo standard library provides primitives only (`Endian`, byte swaps,
  `bitcast`, fixed-size scalar bit access, `List`/`Span`) and no format-driven
  `struct` packer.
- A close community implementation exists: `amarbaro/mojo-struct` (moved to
  `amarbaro/mojo-libs/libs/struct`), Apache-2.0, "Python struct for Mojo,
  CPython 3.14 semantics", package `pystruct`, with a `Value` list API. It
  overlaps heavily but targets CPython 3.14. No code was copied; proceed with
  an independent implementation pinned to CPython 3.12.3, and record the
  distinction in release documentation.
- Existing PyroMojo `msgpack`, `audioop`, and `resampy` code contains related
  manual byte/endian patterns and a flat tagged value model, but no shared
  reusable `struct` module. The `struct` port will have no cross-library
  dependency.

## 3. Recommended v0.1.0 API

- **Typed layer:** `BinaryWriter` (owned output list, explicit `Endian`),
  `BinaryReader` (owns moved-in buffer, cursor, explicit `Endian`), and
  stateless `read_*_at` / `write_*_at` functions on `Span` with explicit
  bounds checks.
- **Format layer:** `StructFormat`, `FieldSpec`, `StructValue` (flat tagged
  representation: signed int, unsigned int, float, bool, bytes), and
  `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, `iter_unpack`
  (eager `List[List[StructValue]]`).
- **Supported format modes:** explicit `=`, `<`, `>`, `!`; standard sizes, no
  alignment; characters `x c b B ? h H i I l L q Q e f d s p`; CPython-compatible
  whitespace/count grammar for the supported subset.
- **Errors:** Mojo `Error` with stable category prefixes (`format:`, `value:`,
  `buffer:`, `offset:`, `size:`); no Python exception-class or message parity.
- **Intentional differences:** eager repeated unpack; non-negative offsets only
  (recommended); rejected `@`/unprefixed native formats and `n`/`N`/`P`;
  clean behavior for `0p`; no Python dynamic object/buffer-protocol coercion;
  no module-global format cache (`StructFormat` reuse instead).

## 4. Included and deferred features

### Included in v0.1.0

- Tier 1 typed writer/reader and scalar codec primitives with explicit endian
  and bounds/range checks.
- Tier 2 format parser, reusable `StructFormat`, `FieldSpec`, `StructValue`,
  module functions, standard byte orders, standard chars `x c b B ? h H i I l
  L q Q e f d s p`, non-negative offsets, repeated records, documented
  deviations.
- `e` included only if Phase 2/3 differential tests prove CPython parity for
  rounding, subnormals, signed zero, inf/NaN, and overflow boundary; otherwise
  defer `e`.

### Deferred to post-v0.1.0

- Native `@` byte order/alignment, unprefixed native default, native `l`/`L`
  platform sizes, `n`/`N`/`P`.
- Format input as bytes, CPython negative-offset rule, borrowed-span cursor
  storage, format cache, compile-time format parameters, cross-platform native
  ABI support.

### Unsupported / deferred indefinitely in this design

- Python dynamic object coercions, arbitrary buffer-protocol integration,
  Python exception hierarchy/messages, lazy generators, `Struct`
  identity/cache semantics, CPython `SystemError` quirks.

## 5. Existing Mojo overlap summary

| Source | Overlap | Decision |
|---|---|---|
| Mojo stdlib (`Endian`, `bit`, `memory.bitcast`, `simd` fixed-array bytes, `List`/`Span`) | Primitives | Reuse; do not duplicate endian/bitcast logic. |
| `amarbaro/mojo-struct` (Apache-2.0, CPython 3.14) | Direct CPython-struct-like library | Independent implementation; no code copied; no dependency; pin reference to CPython 3.12.3. |
| Other community codecs (`magmalake/thrift.mojo`, `avro.mojo`, `gld-kiln`, `EmberSerde`, `morph`, `mojo-msgpack`) | Protocol/serialization frameworks | No dependency; context only. |
| PyroMojo `msgpack`, `audioop`, `resampy`, `bitarray` | Manual byte/endian helpers, tagged value pattern, framing | Conceptual precedent only; no cross-library imports. |

## 6. Proposed implementation architecture

Package `mojo_struct` under `libraries/struct/mojo/mojo_struct/` with modules:

- `codec.mojo` — scalar endian/bit conversion and checked arithmetic helpers.
- `writer.mojo` — `BinaryWriter` and `write_*_at`.
- `reader.mojo` — `BinaryReader` and `read_*_at`.
- `value.mojo` — `StructValue` tagged value model with explicit copy/move/deinit.
- `format.mojo` — parser, `FieldSpec`, `StructFormat`, format-level
  pack/unpack/iter functions.
- `__init__.mojo` — public exports only.

Tests under `tests/mojo`, `tests/python_compat`, `tests/vectors`; benchmarks
under `benchmarks/`; no Python runtime dependency in the library; differential
CLI/framing lives in tests. Validate before mutate, check all bounds before
indexing, perform range/size overflow checks, and avoid storing borrowed spans
in structs. Detailed architecture is in [`architecture.md`](architecture.md).

## 7. Major technical risks

1. **Floating-point parity (highest):** Mojo float narrowing/overflow behavior
   differs from CPython and NaN payload behavior is subtle; `e`/`f` need
   differential validation over boundaries, subnormals, ties, inf/NaN before
   shipping. If `e` cannot be proven, defer it.
2. **Process-aborting bounds errors:** any unchecked index crashes; all public
   paths require explicit checks and adversarial tests.
3. **Native vs standard layout:** native alignment and pointer/long sizes are
   host-dependent; deferring them avoids silently wrong layouts but is a
   compatibility limitation that must be documented prominently.
4. **Dynamic value overhead:** `StructValue` lists and eager repeated unpack
   allocate; benchmark after correctness, do not optimize prematurely.
5. **Format/size DoS:** repeat-count overflow, huge size arithmetic, and
   malformed formats need checked arithmetic and rejection tests.
6. **Compatibility contract drift:** exact CPython 3.12.3 oracle must be
   enforced; do not silently use another Python version. (`amarbaro/mojo-struct`
   documented a CI oracle-version fallback incident, reinforcing this rule.)
7. **Ownership/borrow pitfalls:** `List` copies vs moves and borrowed spans
   have Mojo-specific semantics; follow repository constructor patterns and
   keep tests for ownership independence.
8. **Pixi unavailable:** isolated workspace/lockfile validation cannot be
   claimed until Pixi is available and actually executed.

## 8. Open questions for review

1. Confirm the v0.1.0 deferral of `@`/unprefixed native formats and `n`/`N`/`P`
   (recommended: yes; explicit rejection with documentation).
2. Confirm rejecting negative offsets in `unpack_from`/`pack_into`
   (recommended: yes for v0.1.0 clarity; revisit CPython's narrow rule in
   Tier 3).
3. Confirm the `0p` behavior deviation from CPython's `SystemError`
   (recommended: clean empty bytes result and document, or clean `Error`;
   must choose one before tests).
4. Confirm whether `e` ships in v0.1.0 only after the float-parity gate passes
   (recommended: gate; defer if necessary).
5. Confirm naming: `StructFormat` (recommended) versus also providing a
   `Struct` alias; confirm public API export list.
6. Confirm whether `pack_into` must guarantee no partial mutation on validation
   failure (recommended: yes; validate all values/bounds before writing).
7. Confirm whether `BinaryWriter.data`/`endian` and `BinaryReader.data`/`endian`
   are public fields or methods (recommended: follow repo style, keep safe
   access; exact ownership API to be validated in Phase 2).
8. Confirm whether module-level functions should cache parsed formats
   (recommended: no global cache in v0.1.0; document `StructFormat` reuse).
9. Confirm whether format strings supplied as bytes are truly deferrable
   (recommended: yes; `String` only in v0.1.0).
10. Confirm that the independent implementation route relative to
    `amarbaro/mojo-struct` is preferred (recommended: yes, with CPython 3.12.3
    pin and no code reuse).

## 9. Phase 2 implementation sequence

1. **Workspace setup (when implementation starts):** create `libraries/struct/`
   package and test layout, isolated `pixi.toml` following existing library
   conventions; do not fabricate a lockfile without actual resolution. Use the
   pinned `.pixi/envs/default/bin/mojo` toolchain directly if Pixi CLI remains
   unavailable.
2. **Scalar codec:** implement checked bounds helpers and integer/float
   encode/decode for explicit `Endian` using verified bit/endian primitives;
   add native tests for all widths, boundaries, both endians, and OOB guards.
3. **Value model:** implement `StructValue` with tags, constructors/accessors,
   deep copy/move/deinit; test independence and wrong-kind errors.
4. **Format parser/layout:** implement prefix validation, whitespace/count
   grammar, supported char table, checked size arithmetic, `FieldSpec`,
   `StructFormat`, `calcsize`; differential-test valid/invalid formats against
   CPython 3.12.3.
5. **Format operations:** implement `pack`/`unpack`/`pack_into`/`unpack_from`/
   `iter_unpack` with validate-before-mutate semantics; add golden vectors,
   range/size/offset/string/boolean tests, and adversarial cases.
6. **Typed API:** implement `BinaryWriter`, `BinaryReader`, `write_*_at`,
   `read_*_at`; test ownership, cursor invariants, zero-copy span operations,
   and bounds behavior. Validate float/Float16 parity and decide `e` inclusion.
7. **Differential harness:** implement the framed batch CLI and Python compat
   tests using exact `/usr/bin/python3.12`; add seeded randomized categories
   and regression fixtures for every discovered issue.
8. **Repository integration and docs:** register test orchestration/manifests
   only per conventions; update `THIRD_PARTY_NOTICES.md` with the CPython
   reference entry; write README/IMPLEMENTATION_NOTES at implementation/review
   phases; run all native/differential/vector/static checks that are available
   and report actual results.

Phase 5 benchmarking and release phases follow only after Phases 2–4 pass.

## 10. Exact files created or modified in Phase 1

Created under `libraries/struct/` (documentation only):

- `README.md` — reconnaissance status and document index.
- `docs/reference-audit.md`
- `docs/mojo-capability-audit.md`
- `docs/ecosystem-audit.md`
- `docs/api-scope.md`
- `docs/architecture.md`
- `docs/testing-strategy.md`
- `docs/benchmark-design.md`
- `docs/toolchain-feasibility.md`
- `docs/PHASE1_REPORT.md` (this file)

No production source, tests, benchmarks, manifests, lockfiles, root scripts,
or other libraries were modified. No commits, pushes, or tags were created.

## 11. Validation commands executed and actual results

Executed in the Phase 1 environment:

- `./.pixi/envs/default/bin/mojo --version` (with `MODULAR_HOME`) →
  `Mojo 1.2.0 (2016d0cd)`.
- `/usr/bin/python3.12 --version` → `Python 3.12.3`.
- `which pixi` → no output (Pixi CLI unavailable; no Pixi validation claimed).
- `git status --short`, `git branch --show-current`, `git log --oneline -5` →
  branch `main`; prior committed release state at `06e9763`; working tree
  clean before Phase 1 documentation creation.
- Mojo capability probes (`/tmp/mojo_probe_final.mojo`,
  `/tmp/mojo_probe_own2.mojo`, `/tmp/mojo_probe_bs.mojo`,
  `/tmp/mojo_probe_own4.mojo`, `/tmp/mojo_probe_oob.mojo`,
  `/tmp/mojo_probe_span_struct.mojo`, plus earlier probes) — compiled and
  executed; results recorded in `mojo-capability-audit.md` and
  `toolchain-feasibility.md`.
- CPython 3.12.3 `struct` probes — executed; results recorded in
  `reference-audit.md`.
- GitHub repository search queries — executed with results recorded in
  `ecosystem-audit.md`; `org:modular binary` hit rate limit and was recorded as
  incomplete.

Documentation tree validation executed after writing the Phase 1 files:

- Required files present: all 9 Phase 1 documents under `libraries/struct/docs/`
  plus `libraries/struct/README.md`.
- `git status --short` shows only `?? libraries/struct/` (untracked Phase 1
  documentation directory); `git diff --stat` is empty (no tracked files
  modified).
- No production Mojo source, tests, benchmarks, manifests, or lockfiles exist
  under `libraries/struct/`.
- Trailing-whitespace scan on the created Markdown files: clean.
- No commit, push, or tag was created.

## 12. Remaining uncertainties

- Exact Float16/Float32 rounding/overflow parity with CPython 3.12.3 is not
  established; gate `e` (and verify `f`) in Phase 2/3.
- Borrowed-span struct lifetime handling in Mojo 1.2.0 is unverified; design
  avoids relying on it.
- Cross-target native C ABI mapping for Tier 3 is unverified.
- Memory-allocation failure semantics and reliable peak-memory measurement are
  unverified.
- GitHub search limitations (no unauthenticated code search; rate limit on one
  query) mean ecosystem absence is scoped to the recorded queries.
- Pixi solve/install/lock validation remains unrun until Pixi is available.
