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

## Benchmarks

The benchmark runner compares in-process Mojo operations with CPython 3.12.3's `_bisect`-accelerated functions. Search-only operations are separate from insertion. Single insertion starts from a prepared copy per sample; repeated insertion measures a sequence evolving within each sample. Setup and list copies are outside both timed regions. Every timing workload has an exact correctness gate outside the timed region.

These are batch-workload timings, not isolated per-call or algorithm-only measurements. The CPython search loop uses a generator expression consumed by `sum`, while the Mojo harness uses a compiled loop and Int64 checksum; caller-loop and aggregation overhead therefore differ and are included in the timed batch. Interpret results as workload-level comparisons only, not per-call performance claims. The report records the CPU model and `platform.platform()` OS/platform string; it does not record a hostname.

```bash
pixi run --manifest-path libraries/bisect/pixi.toml benchmark
pixi run --manifest-path libraries/bisect/pixi.toml benchmark --smoke --output /tmp/bisect-smoke.json
```

See [benchmark methodology](benchmarks/README.md). Running the benchmark writes results to `benchmarks/results/`; no benchmark results are committed by this implementation task.
