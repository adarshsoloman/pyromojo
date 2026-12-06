# Bisect (Mojo port)

## Release status

- **Status:** `bisect-v0.1.0` source release; no package artifact is provided.
- **Toolchain:** Mojo 1.2.0 (`2016d0cd`), with the Bisect Pixi environment pinned to CPython 3.12.3 for differential testing.

This library provides generic binary-search insertion points and sorted insertion over caller-owned `std.collections.List[T]` values.

## Public API

The module exports exactly four function names: `bisect_left`, `bisect_right`, `insort_left`, and `insort_right`. Each is overloaded to support an omitted upper bound (resolved to `len(a)`), an explicit lower bound, and explicit bounds. To specify `hi` without a positional `lo`, use the keyword-only `hi` overload.

```mojo
from std.collections import List
from mojo_bisect import bisect_left, bisect_right, insort_left, insort_right

var values = List[Int64]()
values.append(1)
values.append(2)
values.append(2)
values.append(4)

var left = bisect_left(values, 2)              # 1
var right = bisect_right(values, 2)            # 3
var bounded = bisect_left(values, 2, 2, 4)     # 2
var named_hi = bisect_right(values, 2, hi=4)   # 3

insort_left(values, 2)                         # before existing equals
insort_right(values, 3, lo=0, hi=5)             # after equals in [0, 5)
```

Search functions do not mutate the list and return an `Int` insertion index. `insort_left` and `insort_right` mutate the caller's list and have no return value. Their item parameter is passed using Mojo's `var` convention and transferred into the list after a successful search.

### Overload signatures

Each search function has these Mojo overloads; `bisect_right` has the same shapes as `bisect_left`:

```mojo
def bisect_left[T: Comparable](a: List[T], x: T) raises -> Int
def bisect_left[T: Comparable](a: List[T], x: T, lo: Int) raises -> Int
def bisect_left[T: Comparable](a: List[T], x: T, lo: Int, hi: Int, /) raises -> Int
def bisect_left[T: Comparable](a: List[T], x: T, lo: Int = 0, *, hi: Int) raises -> Int
```

The explicit four-argument overload is positional-only, including `a`, `x`, `lo`, and `hi`. The keyword-only-`hi` overload allows `hi` to be named and defaults `lo` to zero. The first two overloads resolve an omitted `hi` to `len(a)`; there is no `hi=None` or sentinel argument.

Each insertion function has the corresponding overloads and no return value:

```mojo
def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T) raises
def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int) raises
def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int, hi: Int, /) raises
def insort_left[T: Comparable & Movable & Deinitable](mut a: List[T], var x: T, lo: Int = 0, *, hi: Int) raises
```

`insort_right` has the same shapes as `insort_left`. All overloads are `raises` because invalid bounds raise Mojo `Error`.

### Duplicate behavior

- `bisect_left` locates the first insertion point before equal values; `insort_left` inserts there.
- `bisect_right` locates the first insertion point after equal values; `insort_right` inserts there.
- The implementation uses `<` in the CPython-compatible operand direction. It does not check equality to determine a search result.

## Bounds and errors

The searched interval is half-open: `[lo, hi)`. Valid bounds must satisfy:

```text
0 <= lo <= hi <= len(a)
```

If `hi` is omitted, it is set to `len(a)`. `hi=None` and sentinel values are not part of the Mojo API. Invalid bounds raise these stable Mojo errors before searching or mutating:

- Negative `lo`: `Error("lo must be non-negative")`
- Negative `hi`: `Error("hi must be non-negative")`
- `lo > hi`: `Error("lo must not exceed hi")`
- `lo > len(a)`: `Error("lo must not exceed list length")`
- `hi > len(a)`: `Error("hi must not exceed list length")`

This is intentionally stricter than CPython's handling of some invalid bounds. Mojo does not provide Python `ValueError`/`IndexError` class parity; callers receive Mojo's generic `Error`.

## Reference and licensing

CPython 3.12.3's standard-library `bisect` module (PSF-2.0) is used only as a behavioral reference in tests and differential comparisons. No CPython source is vendored or copied into the implementation; the Mojo code is an independent implementation. See the [third-party notices](../../THIRD_PARTY_NOTICES.md#bisect-native-mojo-port).

## Generic types and limitations

Searches are generic over `T: Comparable`. Mojo 1.2.0 compiler tests cover `Int64`, `Float64`, `String`, and a custom `Score` struct that conforms to `Comparable`. The standard `Comparable` trait requires both ordering and equality even though the algorithm itself uses only `<`; the compiler did not permit `<` for a generic type constrained only by `AnyType`. Insertion additionally requires `Movable` and `Deinitable`, as required by `List.insert` and error-safe ownership transfer.

This is a typed Mojo library, not a drop-in Python sequence protocol. It does not support:

- `key` callables.
- The Python aliases `bisect` and `insort`.
- Mixed element types or Python's dynamic comparison behavior.
- Arbitrary Python sequences or custom Python `.insert()` methods.
- Python exception-class parity.

`Float64` values use their native comparison behavior. NaN is not totally ordered; this library does not promise a meaningful sorted insertion position for lists containing NaN.

## Development and tests

From the repository root:

```bash
pixi install --manifest-path libraries/bisect/pixi.toml
pixi run --manifest-path libraries/bisect/pixi.toml test
pixi run --manifest-path libraries/bisect/pixi.toml test-python
pixi run --manifest-path libraries/bisect/pixi.toml build-cli
```

The private CLI exists only as a differential-test boundary; it is not a public API. The Python compatibility suite asserts that CPython's `bisect` functions are the installed `_bisect` accelerator and compares search indices and mutated lists for valid Int64 cases. Strict invalid-bound behavior is tested natively.

## Performance Benchmarks

The full benchmark compares the in-process Mojo implementation with CPython 3.12.3's verified `_bisect` C accelerator. Search and insertion are measured separately. Results are batch-workload comparisons, not isolated per-call latency or algorithm-only timings.

### Methodology and environment

- Search sizes: 10, 1,000, and 100,000; insertion sizes: 10, 1,000, and 10,000.
- Five query distributions: beginning, middle, end, random, and duplicate-heavy.
- Three warm-up iterations and 15 measured samples per workload. Search batches contain 512 queries; repeated-insertion batches contain 128 insertions. Single-insertion samples time one insertion, selected from a 512-query pool.
- Two full runs were performed. Each run generated 90 workload records; all 90 were marked as passing the benchmark's recorded correctness gates.
- Environment: AMD Ryzen 7 6800H with Radeon Graphics (x86_64), 15,528,948 kB RAM (5,355,204 kB available at the initial pre-run snapshot), Ubuntu 24.04.5 LTS, Linux 7.0.0-28-generic, Mojo 1.2.0 (`2016d0cd`), CPython 3.12.3, and Pixi 0.86.0. The Python functions were verified to be the `_bisect` accelerator.

### Run 1 results

“Mojo faster” counts cases where the Python median divided by the Mojo median was greater than 1. These ratios compare complete batches under this harness only.

| Operation | Mojo faster | Observed batch-speedup range |
|---|---:|---:|
| `bisect_left` | 15/15 | 4.98×–9.19× |
| `bisect_right` | 15/15 | 2.58×–8.67× |
| `insort_left` (single) | 15/15 | 1.23×–5.40× |
| `insort_left` (repeated) | 15/15 | 2.51×–4.71× |
| `insort_right` (single) | 12/15 | 0.21×–4.82× |
| `insort_right` (repeated) | 15/15 | 1.94×–3.59× |

### Run 2 observations

Run 2 also had Mojo batches shorter in 15/15 cases for both search operations, `insort_left` single and repeated, and `insort_right` repeated. `insort_right` single was shorter in 13/15 cases. Across matching cases, the run 2 / run 1 Mojo median ratios ranged as follows:

| Operation | Mojo faster in Run 2 | Run 2 / Run 1 Mojo median range |
|---|---:|---:|
| `bisect_left` | 15/15 | 0.99×–1.02× |
| `bisect_right` | 15/15 | 0.94×–1.54× |
| `insort_left` (single) | 15/15 | 0.92×–1.55× |
| `insort_left` (repeated) | 15/15 | 1.00×–1.91× |
| `insort_right` (single) | 13/15 | 0.85×–1.20× |
| `insort_right` (repeated) | 15/15 | 0.73×–2.06× |

CPython medians also varied between runs, reaching a 3.04× run-to-run ratio in a single-insertion case. The ranges above describe variation between run medians, not speedups against Python.

### Interpretation and limitations

Both search operations were faster in all 15 Run 1 workloads. `insort_left` was faster in all 15 single and repeated workloads; single `insort_right` was faster in 12/15, and repeated `insort_right` in all 15. Insertion results were notably variable: Mojo's single-insertion timing coefficient of variation (CV) reached 384.7% in Run 1. Some very short samples had large outliers, so those medians are not evidence of stable per-call performance.

- CPython search timing uses a generator expression consumed by `sum`; Mojo uses a compiled loop and an Int64 checksum. Caller-loop and aggregation overhead differ and are included in the measured batches.
- Results are batch-workload timings, not isolated per-call function latency.
- Insertion includes list element movement, which is generally O(n); these results do not isolate binary-search cost from shifting elements.
- The single-insertion harness records a 512-item query pool although each sample times one insertion. Its correctness gate checks the final selected sample's insertion result, not every selected query across all measured samples. Interpret those rows cautiously.
- The measurements are from one host; other hardware, operating systems, and architectures were not tested. No universal performance guarantee is implied.

The full report contains per-workload medians, minimums, maximums, CVs, and both-run analysis: [Bisect v0.1.0 performance benchmark report](benchmarks/performance-report.md). Raw JSON and console logs were retained locally for verification and are not included in the repository.

To reproduce the full run or execute a smoke check:

```bash
pixi run --manifest-path libraries/bisect/pixi.toml benchmark
pixi run --manifest-path libraries/bisect/pixi.toml benchmark --smoke --output /tmp/bisect-smoke.json
```

See [benchmark methodology](benchmarks/README.md). Full-run JSON defaults to `benchmarks/results/bisect_benchmarks.json`; use `--output` to choose another location.
