# PyroMojo Difflib v0.1.0 — Phase 1 Reconnaissance & Design

- **Status:** Research and design complete; no implementation files or configuration were changed.
- **Reference:** CPython 3.12.3 `difflib`
- **Target:** Mojo 1.2.0 (`2016d0cd`)
**Report date:** 2026-12-12

## 1. Executive summary

A useful, predominantly native Mojo Difflib v0.1.0 is technically feasible. The recommended foundation is a faithful implementation of CPython's `SequenceMatcher` matching-block algorithm, not a minimal-edit Myers diff. That choice is necessary if matching blocks, opcodes, ratios, and downstream text output are expected to agree with CPython on repeated elements and tie cases.

The practical first release should include the core matching model, exact matching-block/opcode behavior, ratio bounds, `get_close_matches` for strings, and eager unified/context diff formatting. The public surface should be deliberately narrower than Python's dynamic sequence protocol: start with owned `List[T]` sequences whose elements meet the verified Mojo dictionary-key/equality requirements, and offer Unicode `String` helpers where scalar conversion is verified. Runtime user-supplied `isjunk` callbacks are a gate: compile-time-specialized predicates worked in a probe, but a runtime captured closure did not compile using the tested Mojo 1.2.0 forms. Do not promise that feature until an exact API has a passing compiler experiment.

`Differ`/`ndiff`, `restore`, `HtmlDiff`, and `diff_bytes` should be deferred. They depend on intraline alignment, lazy iterators, encoding/surrogate handling, HTML generation, and callback behavior, respectively; adding all of them would make the first release too broad. This recommendation is an independent native implementation, not a port of another project's algorithm.

## 2. Scope, evidence, and repository conventions

### Verified environment and boundaries

- `python3.12 --version` reports **Python 3.12.3**. The local reference source is `/usr/lib/python3.12/difflib.py`; upstream pinned source is [CPython v3.12.3 `Lib/difflib.py`](https://github.com/python/cpython/blob/v3.12.3/Lib/difflib.py).
- The system `mojo` resolves to **Mojo 1.0.0**, which is not the target and was not used as evidence for target feasibility. The cached repository Pixi environment's compiler reports **Mojo 1.2.0 (`2016d0cd`)** when invoked with its environment paths explicitly set.
- Pixi CLI is unavailable in this checkout. The cached environment can run the compiler, but this reconnaissance did not install dependencies or alter environment configuration. A Pixi install/solve was therefore not performed.
- No root or library files were changed during reconnaissance. Temporary compiler probes were outside the repository and removed.

### Conventions to follow

The Bisect, Heapq, and Statistics examples use isolated library directories with their own `mojo/`, `tests/mojo/`, `tests/python_compat/`, `benchmarks/`, `README.md`, `pixi.toml`, and `pixi.lock`. Statistics separates implementation modules behind `mojo_statistics/__init__.mojo`; tests use `std.testing.TestSuite`; Python compatibility tests compare a native CLI/driver against a pinned CPython reference. Library README files explicitly state status, supported API, toolchain, behavior differences, and commands to test. Root orchestration delegates into isolated library environments.

The repository architecture requires libraries to remain independent, test outputs to be reproducible, deviations to be explicit, and core measured functionality to be native Mojo rather than FFI/Python interop. Follow those conventions; do not introduce a shared abstraction for a single consumer. Recommended initial package layout:

```text
libraries/difflib/
├── mojo/mojo_difflib/
│   ├── __init__.mojo
│   ├── sequence_matcher.mojo
│   ├── model.mojo
│   └── text_diff.mojo
├── tests/
│   ├── mojo/
│   ├── python_compat/
│   └── vectors/
├── benchmarks/
├── README.md
├── pixi.toml
└── pixi.lock
```

This is a proposal, not a created directory. The `model.mojo` split is justified only if `Match`/`Opcode` records are reused across modules; otherwise keep the first implementation smaller.

## 3. CPython 3.12.3 API inventory

The pinned CPython source is the behavioral authority. Signatures below are Python 3.12.3 signatures; Mojo names/signatures should be documented as a typed native API rather than represented as drop-in Python compatibility.

| API and signature | Purpose, types, key behavior | Edge cases, cost, and dependencies | Recommendation |
|---|---|---|---|
| `SequenceMatcher(isjunk=None, a='', b='', autojunk=True)` | Stateful comparator for two hashable-element sequences. `set_seq1(a)`, `set_seq2(b)`, and `set_seqs(a,b)` replace inputs; detailed preprocessing for `b` is cached, making a fixed `b` efficient across many `a` values. | Matching is order-sensitive. Tie-breaking selects the earliest start in `a`, then earliest in `b`. Custom junk excludes anchors but equal junk adjacent to an interesting block can extend it. Autojunk examines only `b`, only for length >= 200; it marks values with count `> len(b)//100 + 1` as popular. Popular values are excluded from anchor indexing but may be included by later extension. | **INCLUDE** as the foundation, subject to a runtime callback probe. Begin with explicit typed sequences; document constructor/default differences. |
| `find_longest_match(alo=0, ahi=None, blo=0, bhi=None) -> Match(a,b,size)` | Finds a longest contiguous match in the specified half-open ranges; returns earliest tie as above. With junk enabled, finds a junk-free anchor then expands over matching junk on both sides. | No match gives `(alo,blo,0)`. Invalid/out-of-range bounds need deliberate policy. Depends on the `b` index and equality/hash semantics. Core search cost is data-dependent; worst case quadratic in sequence lengths. | **INCLUDE**. Bounds/error parity can be documented as a native deviation. |
| `get_matching_blocks()` | Returns monotonically ordered `Match(a,b,size)` records and a final sentinel `(len(a),len(b),0)`; adjacent contiguous matching blocks are merged. Cached after first call. | Empty/identical sequences and sentinel are important compatibility cases. Uses an explicit work queue in CPython rather than recursive calls to avoid recursion-depth failures. Depends on repeated `find_longest_match`. | **INCLUDE**. |
| `get_opcodes()` | Returns `(tag,i1,i2,j1,j2)` records with tags `replace`, `delete`, `insert`, `equal`, spanning the inputs in order. Cached. | Empty gaps do not emit empty operations; replacement can represent unequal spans. Depends on matching blocks. | **INCLUDE**. Use a typed tag enum/record internally, with a documented string conversion at the public/output boundary. |
| `get_grouped_opcodes(n=3)` | Lazily groups opcodes around changes, trimming long equal spans to `n` context items and splitting groups across gaps. | Nonpositive `n` is not a useful supported contract; CPython mutates the cached opcode list while trimming edge context, an observable implementation detail not worth reproducing. Depends on opcodes. | **INCLUDE** as an eager `List[List[Opcode]]`; specify how `n < 0` is rejected and do not claim lazy-generator parity. |
| `ratio()` | `2*M/(len(a)+len(b))`, where `M` sums matching-block lengths. Returns `1.0` for two empty inputs. | Result can depend on input order (e.g. `tide`/`diet`). Float result is not an edit-distance metric. Requires matching blocks. | **INCLUDE**, with exact algorithm and Float64 result. |
| `quick_ratio()` | Upper bound on `ratio()` using multiset intersection counts, ignoring order. | Must count duplicates with multiplicity. Caches full element frequencies for `b`. Depends on key/hash support. | **INCLUDE**. |
| `real_quick_ratio()` | Upper bound based only on sequence lengths: `2*min(len(a),len(b))/(len(a)+len(b))`. | Empty/empty returns `1.0`. | **INCLUDE**. |
| `get_close_matches(word, possibilities, n=3, cutoff=0.6)` | Filters candidates through real-quick, quick, then full ratio; returns at most `n`, ranked by descending score. | Requires `n>0` and `0<=cutoff<=1`. CPython uses tuple ordering for ties, so string candidates with equal scores are ordered lexicographically descending; non-orderable tied candidate objects can fail. Depends on `SequenceMatcher` and ranking. | **INCLUDE** for `String` inputs only, with explicit deterministic tie semantics and native errors. |
| `unified_diff(a,b,fromfile='',tofile='',fromfiledate='',tofiledate='',n=3,lineterm='\n')` | Generator of text lines encoding compact inline changes and context. Inputs are sequences of line strings; headers and hunk ranges use supplied metadata. | Identical inputs produce no output. Content lines are preserved as supplied, including missing final newline; `lineterm` applies to control/header lines, not by normalizing content. Hunk grouping and zero/one-line ranges are subtle. Depends on opcodes/grouped opcodes. | **INCLUDE** as an eager list of output lines initially; document materialization difference. |
| `context_diff(a,b,fromfile='',tofile='',fromfiledate='',tofiledate='',n=3,lineterm='\n')` | Generator in before/after context-diff format. Same line-sequence model and metadata convention as unified diff. | Identical inputs emit no delta. Missing terminators and `lineterm=''` must be preserved. Depends on grouped opcodes. | **INCLUDE**, after unified-diff grouping/range tests pass. |
| `Differ(linejunk=None,charjunk=None)`; `compare(a,b)` | Produces human-readable line deltas with `'- '`, `'+ '`, `'  '`, and synthetic `'? '` intraline guides. `linejunk`/`charjunk` are callbacks. | Similar-line selection uses a `0.75` cutoff and nested `SequenceMatcher`s; no claim of minimality. Input convention is individual lines, normally newline-terminated, though the implementation does not enforce it. Expensive pairwise work can occur for replace regions. | **DEFER**; intraline behavior, callbacks, and output spacing enlarge scope. |
| `ndiff(a,b,linejunk=None,charjunk=IS_CHARACTER_JUNK)` | Convenience generator around `Differ.compare`. Default character junk is space and tab, not newline. | Output includes synthetic `'? '` records and should be reversible with `restore`. Depends on `Differ`. | **DEFER** with `Differ`. |
| `restore(delta,which)` | Selects original (`which=1`) or revised (`which=2`) lines from an `ndiff`-style delta and strips two-character prefixes. | Does not validate the full delta; unrelated and guide lines are ignored. It is small, but useful compatibility depends on `ndiff` format. | **DEFER** until `ndiff` is implemented. |
| `HtmlDiff(tabsize=8,wrapcolumn=None,linejunk=None,charjunk=IS_CHARACTER_JUNK)`; `make_file(...,context=False,numlines=5,*,charset='utf-8')`; `make_table(...,context=False,numlines=5)` | Generates side-by-side HTML with line and intraline highlights; `make_file` returns a complete HTML document. | Large formatting surface; description strings are interpreted as unescaped HTML (must be escaped when untrusted). Anchors, context navigation, wrapping, tab expansion, and charset output need security and exact-output tests. Depends on `ndiff`/Differ-like matching. | **DEFER**. |
| `diff_bytes(dfunc,a,b,fromfile=b'',tofile=b'',fromfiledate=b'',tofiledate=b'',n=3,lineterm=b'\n')` | Adapts a text-diff callable to byte-line sequences using lossless surrogate-escape decode/re-encode, returning byte lines. | All arguments other than `n` are bytes-oriented. Requires exact byte round-trip for arbitrary encodings and a callable with the expected argument shape. Mojo `String` alone is not a substitute for arbitrary bytes. | **DEFER**. |
| `IS_LINE_JUNK(line)` / `IS_CHARACTER_JUNK(ch)` | Legacy/example predicates: line is blank or a single `#`; character is space or tab. | `IS_LINE_JUNK` is not the recommended `Differ` default; dynamic popularity heuristic generally handles line noise better. | **EXCLUDE** as standalone public compatibility goals in v0.1; may be added with `Differ`. |
| `Match(a,b,size)` | Named tuple value returned by `find_longest_match` and matching-block methods. | Fields are indices/length; tuple equality and unpacking are Python-specific protocol behavior. | **INCLUDE** as a Mojo value record with documented field names. |

### Locally verified CPython observations

- `SequenceMatcher` signature and `get_close_matches`, diff formatter, `Differ`, `restore`, `HtmlDiff`, `diff_bytes` signatures were inspected against the local 3.12.3 runtime.
- Autojunk is disabled at `len(b)=199`; at `200`, a value repeated throughout `b` is popular. CPython's code threshold is exact: popular if its occurrence count exceeds `n//100 + 1`.
- `ratio()` is order-sensitive: `ratio('tide','diet') == 0.25`, reversed is `0.5`. Empty/empty ratio and both upper bounds are `1.0`.
- Equal-score `get_close_matches` selection is influenced by tuple ordering (for strings, lexical tie behavior); preserve with a test rather than assuming stable input order.
- Unified/context formatters return no records for identical inputs and preserve missing final line terminators on content records.
- `diff_bytes` preserves invalid UTF-8 bytes through the round-trip path.

## 4. Algorithm analysis

`SequenceMatcher` builds a value-to-position index (`b2j`) for the second sequence, then for each element of a region in `a` scans matching positions in `b`. A dynamic-programming map tracks the longest junk-free common suffix ending at each matching pair. It chooses maximum length with earliest-`a`, then earliest-`b` tie-breaking. It expands the match to adjacent non-junk values, then matching junk. The algorithm partitions the ranges around that match and repeats using a work queue; final blocks are sorted, adjacent blocks merged, and a dummy sentinel appended.

This is a Ratcliff/Obershelp-family **human-oriented contiguous-match heuristic**, not an LCS or minimal-edit algorithm. Input order, repeated elements, junk, popular-element filtering, and tie-breaking change output. A Myers implementation can be a correct diff while returning different blocks/opcodes; it is not a compatible replacement for this foundation.

The second sequence index and frequency map require hashable keys. The expected and worst-case costs depend on match density; CPython documents best-case linear, worst-case quadratic time, with complicated expected behavior. `b2j` is O(len(b)) space; the matching dynamic maps and queued regions can also grow with input and match structure. Autojunk trades compatibility for speed on long repetitive `b` inputs and is part of observable semantics.

`get_grouped_opcodes` is downstream formatting: trims context and splits at sufficiently long equal runs. Unified/context diff then translate ranges and tags into format-specific headers and line prefixes. Getting hunk range arithmetic and untouched line endings right is a separate correctness task, even after opcode correctness.

## 5. Mojo 1.2.0 feasibility

### Verified capabilities

Mojo 1.2.0 probes in the cached environment compiled basic `Dict[String, List[Int]]`, owned `List` transfer, and `String.codepoints()` iteration. A module-level predicate specialized as a compile-time `def(String) capturing -> Bool` parameter compiled. These capabilities are adequate for a native index, dynamic-programming maps, result records, and a statically selected predicate.

`Codepoint` did **not** satisfy Mojo's `KeyElement` requirement in the probe, so `Dict[Codepoint, ...]` is not presently a verified option. The sequence-key representation should be a verified hashable wrapper/scalar or a one-codepoint `String`; the latter needs performance and exact Unicode behavior testing. Python indexes Unicode scalar positions but can also contain lone surrogate code points. Mojo's valid `String`/`Codepoint` model does not directly promise lone-surrogate parity.

### Unresolved capability

A runtime captured `isjunk` closure was not successfully expressed with the tested Mojo 1.2.0 callback forms. `fn(...)` callback syntax was rejected, and the tested closure signatures did not match the desired runtime callable. The result does **not** prove all Mojo callbacks are impossible; it means that v0.1.0 must not claim arbitrary runtime callback support until an exact API is compiled and exercised. Run one focused callback design experiment at Phase 2 start before fixing the public constructor shape.

### Practical type and ownership boundary

- Native core is feasible with `List[T]`, `Dict[T,List[Int]]`, result `List`s, and explicit state/cache ownership.
- The Python sequence protocol (arbitrary iterables, indexing protocols, dynamic mixed types) is not a direct native Mojo contract. Start with homogeneous, owned Mojo lists.
- Generic sequence support should require only the traits proven necessary for dictionary indexing and equality. Trait syntax and ownership constraints need a small compile probe before finalizing public signatures.
- For text-specific utilities, start with `List[String]` lines. For character-level operations, verify conversion of code points into a supported hashable key and document lone-surrogate exclusion.
- Implement native errors for invalid ranges and parameters. Do not promise Python exception-class/message identity.
- Keep the public API native; Python is appropriate only for reference generation, compatibility tests, and a test-only CLI boundary.

## 6. Scoped ecosystem and duplicate investigation

| Project | Evidence / coverage | Assessment |
|---|---|---|
| [Mojo standard library](https://mojolang.org/docs/std/) | Provides collections, strings, hashing, and algorithms, but no `SequenceMatcher`/difflib module was found in the installed target environment or documented package index. | Building blocks exist; no drop-in standard implementation identified. |
| [conorbronsdon/mojo-diff](https://github.com/conorbronsdon/mojo-diff) | Pure Mojo Myers O(ND) diff with matching-block/opcode/ratio and unified diff API; README describes 11 unified-diff fixtures and 34 tests. Repository is archived (Sep. 24, 2026), MIT, 12 commits, 1 star. It explicitly does not match repeated-line `SequenceMatcher` alignment/autojunk; exact Myers trace is capped at edit distance 4096 and falls back to coarse output. | Useful implementation and security/memory study, but unsuitable as the compatibility foundation. README claims were not independently rerun. Keep license attribution in view if any code is reused; recommendation is not to reuse it. |
| [bobzhang/difflib.mbt](https://github.com/bobzhang/difflib.mbt) | MoonBit port advertises SequenceMatcher, ndiff, unified/context diff, HtmlDiff, diff_bytes, and a 1,456-case CPython differential corpus. Repository metadata showed creation Oct. 1, 2026, 23 commits at lookup. | Not reusable Mojo code and no independent test run. Useful as an API/testing comparison, not evidence of Mojo feasibility or compatibility. |

Activity metadata is a snapshot from the investigation and may change. No result establishes that another library is production-ready. External repositories were inspected for coverage and algorithm choice, not imported or installed.

## 7. Proposed v0.1.0 scope and API shape

### Include

1. `Match` record: `a`, `b`, `size`.
2. `Opcode` record/tag: `tag`, `i1`, `i2`, `j1`, `j2`; conversion to CPython-style string tags for tests/output.
3. `SequenceMatcher[T]` over explicitly supported homogeneous owned lists:
   - sequence setting methods;
   - `find_longest_match`;
   - `get_matching_blocks` including sentinel;
   - `get_opcodes`;
   - `get_grouped_opcodes`;
   - `ratio`, `quick_ratio`, `real_quick_ratio`;
   - autojunk behavior with exact CPython threshold.
4. `get_close_matches` for `String` candidates only, with validated `n`/cutoff and tested tie ordering.
5. `unified_diff` and `context_diff` for `List[String]` line inputs and explicit metadata/context options, returning eager `List[String]` initially.

### Callback decision gate

Treat `isjunk` as **conditionally included**. If a runtime callback prototype compiles, typechecks, and tests captured runtime state in Phase 2, include `isjunk` with the CPython meaning. If it does not, omit the callback from v0.1.0 and clearly state that limitation; do not substitute a fixed whitelist or different heuristic while labeling it compatible. The built-in autojunk behavior can still be implemented without a user callback.

### Recommended native contracts (to confirm with probes)

- Generic matching operates on `List[T]`, where `T` is hashable/equality-comparable under Mojo 1.2.0 traits and can be safely stored/indexed. Do not promise arbitrary sequences, mixed-type Python equality, or all Python hashable objects.
- Text diff inputs are `List[String]` of caller-supplied lines. Preserve each line's bytes/code units and trailing newline state; only control-line `lineterm` is synthesized.
- Native methods return owned Mojo records/lists. No borrowed views or Python named-tuple/generator protocol is promised.
- Invalid bounds, `n <= 0`, and cutoffs outside `[0,1]` raise documented Mojo `Error`; exact Python exception names/messages are not promised.
- Constructor requires an explicit typed sequence or a typed empty matcher form if Mojo inference permits; Python's `a=''`, `b=''`, `isjunk=None` defaults are not automatically assumed.
- `get_grouped_opcodes` and diff helpers can be eager in v0.1; describe allocation/laziness difference.

## 8. Deferred and excluded functionality

- **Deferred:** `Differ`, `ndiff`, and `restore` until intraline formatting and runtime callbacks are resolved. `restore` alone is small but coupled to `ndiff`'s delta grammar.
- **Deferred:** `HtmlDiff`; it has a substantial formatting surface, creates complete HTML output, and filename descriptions are unescaped HTML by default in CPython, requiring careful security documentation.
- **Deferred:** `diff_bytes`; faithful arbitrary-byte round trips require surrogateescape-equivalent behavior beyond ordinary Mojo `String` support.
- **Excluded for v0.1:** CPython's arbitrary Python sequence protocol, mixed element types, named tuple behavior, lazy Python generators, Python exception parity, lone-surrogate text parity, CLI/file-system diff tools, and Python `GenericAlias` behavior.
- **Excluded initially:** separate public legacy junk predicates unless `Differ` is brought into scope.

## 9. Architecture and implementation complexity

Keep the implementation layers independent and small:

```text
model (Match, Opcode/Tag)
       ↑
SequenceMatcher (input ownership, b-index, matching cache, ratio cache)
       ↑
get_close_matches       grouped opcodes → unified/context line formatting
```

Suggested matcher state: owned `a` and `b`; `Dict[T,List[Int]]` index for non-junk/nonpopular anchors; junk/popular sets if callbacks are supported; optional frequency counts for quick ratio; cached matching blocks and opcodes invalidated when either input changes. Do not expose internal maps in the initial public API. Build cached data only when `b` changes. Test that changing one side invalidates exactly the dependent caches.

| Component | Complexity | Main risk |
|---|---|---|
| Match/Opcode records, tags, exports | Low | Public shape and naming drift |
| `b2j`, autojunk, longest match | High | Hash/equality constraints, tie-breaking, junk expansion, repetitive inputs |
| Matching blocks and opcodes | Medium | Queue partitioning, sort/merge/sentinel invariants |
| Ratio bounds/caches | Low–medium | Duplicate multiplicity and asymmetric order behavior |
| Grouped opcodes | Medium | Boundary/range arithmetic and zero context |
| `get_close_matches` | Medium | Cutoff staging, candidate ordering, tie behavior |
| Unified/context formatting | Medium–high | Hunk ranges, control line endings, empty/single ranges, no-final-newline inputs |
| Runtime junk callback | Unresolved | Mojo callback type and closure captures |
| `Differ`/`ndiff`/HTML/bytes | High to very high | Nested matching, output compatibility, Unicode/bytes and security surface |

Do not prematurely optimize. Use named helpers for index construction, one longest-match search, cache invalidation, grouping, and hunk formatting; avoid abstractions that conceal CPython tie/range behavior.

## 10. Native Mojo testing strategy

Use the library's `std.testing.TestSuite` conventions and deterministic inputs. Every matcher test should check matching-block ordering, bounds, equal slices, merged adjacency, and final sentinel—not just a ratio.

- Construction/state: empty, identical, set one sequence repeatedly, cache invalidation, changed `b` preprocessing.
- Matching: no common values, prefix/suffix, ties (earliest `a` then `b`), repeated values, unbalanced lengths, boundaries and empty ranges.
- Autojunk: lengths 199/200; counts exactly at and just above `n//100+1`; only `b` is indexed; behavior disabled with `autojunk=False`.
- Junk callback: only if API probe succeeds; test callback true/false, matching junk extension around anchors, runtime capture mutation behavior if supported.
- Blocks/opcodes: sentinel, adjacency merge, full coverage, reconstruction of `b` from opcodes.
- Ratios: empty/empty, order-sensitive `tide`/`diet`, quick/real bounds always >= exact ratio, duplicates in multiset counts.
- Grouping and text: `n=0`, short and separated hunks, identical input; headers, dates, empty inputs, line endings, control `lineterm`, and no trailing newline.
- Close matches: invalid `n`/cutoff, duplicate candidates, score ties, empty strings, cutoff boundaries.
- Unicode text: ASCII, BMP and supplementary scalar values where Mojo conversion is verified; explicitly skip lone-surrogate parity if unsupported.
- Ownership: mutate original lists after construction only according to documented ownership rules; repeated calls and sequence resets must be deterministic.

## 11. CPython differential test strategy

Pin and verify Python 3.12.3; use a test-only native Mojo CLI as the output boundary. Serialize exact integer indices, tags, blocks, opcodes, and strings as JSON-safe values. Keep deterministic golden fixtures for reviewed boundary cases and a seeded generator (record seed, generator version, and case index) for generated comparisons.

Test exact equality for matching records, opcodes, formatted line arrays, ranking, and errors where the contract promises it. For ratios and upper bounds, compare exact Float64 representation when both use the same arithmetic formula; otherwise use a narrowly justified ULP/absolute criterion, never broad tolerance. Test invalid cases against documented native behavior rather than requiring Python exception identity. For each failure print seed, case index, inputs, operation, expected, actual.

Coverage should include random short sequences over tiny alphabets (to force repeats), longer uniform and skewed distributions (to cross autojunk thresholds), different lengths, empty inputs, Unicode strings, stateful setter call sequences, and junk predicates if the callback is supported. Include metamorphic checks: every equal opcode segment is equal, operations cover both inputs contiguously, and applying opcodes reconstructs the right sequence.

Do not launch formal CPython compatibility work in Phase 1; this is the design for Phase 2's basic native verification and any later dedicated differential phase.

## 12. Performance strategy

Benchmark only after correctness. Compare CPython 3.12.3 and Mojo 1.2.0 on one host with identical deterministic workloads; separate process startup/compilation, construction/preprocessing, and steady-state comparisons. Warm both sides, batch operations, collect at least 7 measured samples after 3 warmups, report medians and variability, and validate exact results before and after timing. Capture CPU, core/thread count, RAM, OS/kernel, compiler flags, tool versions, and benchmark date.

Workload matrix:
- Short (8–32), medium (128–1,024), and large (4,096+ element) sequences.
- Identical, near-identical, completely different, low-entropy/repeated, high-entropy, and highly unbalanced inputs.
- `set_seq2` once/many `set_seq1` values versus reconstructing the matcher each time.
- Core matching, block/opcode materialization, ratio bounds, close matching, and unified/context formatting separately.

Report operation count and sequence lengths; do not compare a Mojo kernel against a Python loop with unrelated allocation/serialization. Do not claim speedups until a measured report exists.

## 13. Compatibility limitations and risks

1. The largest implementation risk is callback representation. Public constructor design should remain provisional until the target compiler proves a runtime predicate interface.
2. `Codepoint` cannot be used directly as a Mojo dictionary key in the tested target; character matching needs a scalar-key conversion decision.
3. Mojo strings do not establish Python lone-surrogate behavior; document Unicode scalar scope or avoid claiming unrestricted Python `str` parity.
4. Generic ownership and trait constraints for stored `List[T]` values need a minimal compiler experiment before API stabilization.
5. API output formats can match without matching Python generator laziness or all protocol details. State this as a native API contract, not full CPython compatibility.
6. Matching quality and opcode output are algorithm-specific. A Myers implementation is not an interchangeable faster backend.
7. Grouped diff range calculations and unescaped `HtmlDiff` descriptions are correctness/security-sensitive.
8. Worst-case quadratic matcher behavior remains; autojunk changes behavior intentionally and must match its exact threshold.
9. Pixi itself is not available in the current shell, so dependency solve/lock validation remains unverified for this reconnaissance.

## 14. Sources

### Authoritative

- [Python 3.12 `difflib` documentation](https://docs.python.org/3.12/library/difflib.html) — API contracts and user-facing behavior. The documentation URL tracks the latest 3.12 maintenance release; exact version-specific implementation claims were cross-checked against the v3.12.3 source and local Python 3.12.3 runtime.
- [CPython v3.12.3 `Lib/difflib.py`](https://github.com/python/cpython/blob/v3.12.3/Lib/difflib.py) — implementation details, signatures, caching, thresholds, and formatting.
- [Mojo 1.2.0 release notes](https://mojolang.org/releases/v1.2.0/) — target-language/library version context.
- [Mojo standard-library index](https://mojolang.org/docs/std/) · [List](https://mojolang.org/docs/std/collections/list/List.md) · [Dict](https://mojolang.org/docs/std/collections/dict/) · [String](https://mojolang.org/docs/std/collections/string/string/String/) · [Codepoint](https://mojolang.org/docs/std/collections/string/codepoint/Codepoint/) · [lambda/callbacks](https://mojolang.org/docs/manual/functions/lambda/) — collection, text, and callable design references. The compiler probes are the evidence for target-specific claims in this report.

### Scoped ecosystem findings

- [conorbronsdon/mojo-diff](https://github.com/conorbronsdon/mojo-diff) — archived pure-Mojo Myers diff.
- [bobzhang/difflib.mbt](https://github.com/bobzhang/difflib.mbt) — MoonBit port and differential corpus claims.
- PyroMojo local conventions: `docs/architecture.md`, `libraries/bisect/README.md`, `libraries/statistics/README.md`, `libraries/heapq/`, and their library-local Pixi/test layouts.

## 15. Phase 2 implementation plan

1. **Backend/compiler experiments:** confirm generic `List[T]` storage, required key/equality traits, mutation/copy semantics, string scalar-to-key conversion, and runtime `isjunk` callback viability in Mojo 1.2.0. Do not alter project environment configuration to make a probe pass.
2. **Data model:** implement `Match`, `Opcode`/tag, range validation, and independent native unit tests.
3. **Second-sequence index:** build `b2j`; implement and test exact autojunk threshold and cache invalidation.
4. **Longest match:** implement tie-breaking, region bounds, junk-free anchor/extension if callbacks are supported.
5. **Blocks/opcodes:** iterative work queue, sorting/merge, sentinel, contiguous reconstruction invariants.
6. **Ratios:** exact match counting, multiset quick bound, length-only upper bound.
7. **Grouping and text formatting:** grouped opcodes, then unified and context output with line-ending/range fixtures.
8. **String candidate matching:** `get_close_matches` after ranking/tie contract tests.
9. **Differential harness and docs:** deterministic CPython 3.12.3 fixtures, documented API/limitations, isolated Pixi workspace using existing PyroMojo conventions.
10. **Stop for review:** Phase 2 is implementation only; defer larger text/HTML/bytes surfaces unless scope is explicitly revised.

## Final recommendation

**Yes — Difflib v0.1.0 is technically feasible as a predominantly native Mojo library.** Implement `SequenceMatcher` faithfully as the core, with typed list inputs, matching blocks/opcodes/ratios, and a constrained set of downstream helpers. The target compiler already supports the core collection primitives. Runtime custom junk callbacks, generic ownership details, and Unicode key representation are the specific Phase 2 probes that must be resolved or explicitly documented as limitations. Defer `Differ`/`ndiff`/`restore`, `HtmlDiff`, and `diff_bytes` rather than offering partial or misleading compatibility.
