# Heapq (Mojo port)

## Release status

- **Version:** v0.1.0
- **Status:** Published monorepo source tag; no separate GitHub Release page or package artifacts

This source release implements and benchmarks the five supported min-heap operations. It is a native Mojo library over `List[Int64]`, not a standalone package.

## Library description

A compact, in-place binary min-heap implementation for integer priority queues. The API follows the supported behavior of Python 3.12's `heapq` module.

## Supported API

The public module is `mojo_heapq`. Every operation receives and mutates the caller-owned `List[Int64]` except where noted. `heapify` accepts arbitrary list order; all other operations require the input list to already satisfy the min-heap invariant.

| Function signature | Return value | Mutation and edge behavior | Complexity |
|---|---|---|---|
| `heapify(mut heap: List[Int64])` | None | Rearranges the list in place; empty and singleton lists are valid. | O(n) |
| `heappush(mut heap: List[Int64], item: Int64)` | None | Appends and restores the heap invariant; an empty list is valid. | O(log n) amortized |
| `heappop(mut heap: List[Int64]) raises -> Int64` | The minimum item | Removes the root; raises `Error("heap is empty")` on an empty list. | O(log n) |
| `heappushpop(mut heap: List[Int64], item: Int64) -> Int64` | The smaller of the incoming item and heap minimum | If the heap is empty or `item <= heap[0]`, returns `item` without mutation. Otherwise replaces the root and restores the invariant. | O(1) no-change path; O(log n) worst case |
| `heapreplace(mut heap: List[Int64], item: Int64) raises -> Int64` | The previous minimum | Always replaces the root, including when the new item is smaller; raises `Error("heap is empty")` on an empty list. | O(log n) worst case |

The `raises` marker above indicates a Mojo operation that can report the documented empty-heap error. Python 3.12 raises `IndexError` for empty `heappop` and `heapreplace`; this port instead raises Mojo's generic `Error` with the message `heap is empty`.

Example using all five operations:

```mojo
from std.collections import List
from mojo_heapq import heapify, heappop, heappush, heappushpop, heapreplace

def main() raises:
    var heap = List[Int64]()
    heap.append(7)
    heap.append(2)
    heap.append(5)
    heapify(heap)

    heappush(heap, 1)
    assert heappop(heap) == 1
    assert heappushpop(heap, 4) == 2
    assert heapreplace(heap, 3) == 4
```

## Supported type and compatibility

- Heap storage is a caller-owned mutable `List[Int64]`.
- Values must fit in the signed 64-bit range, `Int64.MIN` through `Int64.MAX`.
- `heapify` mutates arbitrary input order into a valid heap. The other operations expect their input list to already satisfy the min-heap invariant.
- Empty `heapify`, `heappush`, and `heappushpop` are supported. `heappop` and `heapreplace` on an empty heap raise Mojo `Error("heap is empty")`.
- Python's empty-heap operations raise `IndexError`; the Mojo port uses the repository's general `Error` type, so exception-class compatibility is not provided.
- Equal values are supported. The contract is the heap invariant and operation result, not an exact internal list layout.
- The Python standard library is used only as a compatibility-test reference; it is not a runtime dependency.

## Complexity

| Operation | Expected complexity |
|---|---|
| `heapify` | O(n) |
| `heappush` | O(log n) amortized, including amortized list append |
| `heappop` | O(log n) |
| `heappushpop` | O(1) when no replacement is needed; O(log n) otherwise |
| `heapreplace` | O(log n) worst case |

These are algorithmic expectations, not benchmark results. A capacity-growing list append can take O(n) for an individual insertion while remaining amortized O(1).

## Limitations

This initial version does not provide:

- Python arbitrary-precision integers or generic comparable values.
- Custom comparators or `key` functions.
- Max-heap APIs.
- `merge`, `nlargest`, or `nsmallest`.
- Lazy iterator support or Python bindings.
- A Python runtime dependency.

The implementation depends only on Mojo's standard library and does not depend on another PyroMojo port.

## Reference implementation and licensing

The compatibility oracle is CPython 3.12.3's standard-library `heapq` module, licensed under the Python Software Foundation License (PSF-2.0). It is used only in tests and benchmark comparisons; it is not a runtime dependency and its source is not included here. The Mojo heap operations were independently implemented from the min-heap invariant and algorithm design; source review found no CPython `heapq` code copied or adapted. Similar sift operations reflect the shared heap algorithms, not reused source.

Heapq's original project code is covered by the repository's Apache-2.0 `LICENSE`; there is no Heapq-specific license override. This provenance note is not legal advice.

## Development, tests, and benchmarks

Run commands from the repository root. The repository's pinned compiler is invoked through its venv launcher; do not use a system `mojo` executable.

Build and run the native Mojo suite directly:

```bash
.venv/bin/python .venv/bin/mojo build \
  libraries/heapq/tests/mojo/test_core.mojo \
  -I libraries/heapq/mojo \
  -o build/heapq_test_core
build/heapq_test_core
```

Run the Python compatibility tests against the native CLI, or run the repository-wide test workflow:

```bash
.venv/bin/python scripts/check_compatibility.py --library heapq
.venv/bin/python scripts/run_all_tests.py
```

The tests compare results and logical contents with Python's standard-library `heapq`, check the heap invariant after operations, exercise empty/error and Int64 boundary cases, and run deterministic randomized operation sequences. The CLI under `mojo/cli.mojo` is a private test interoperability boundary, not an additional public API.

Run the full benchmark matrix with CPython 3.12:

```bash
python3.12 libraries/heapq/benchmarks/run_benchmarks.py
```

See [benchmark methodology](benchmarks/README.md), [results](benchmarks/results/report.md), and [raw data](benchmarks/results/raw_results.json). Benchmark results are specific to their recorded host and toolchain; they are not universal performance claims.
