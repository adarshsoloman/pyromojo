# PyroMojo Heapq v0.1.0

This is the first source release of PyroMojo's native Mojo port of the supported Python `heapq` min-heap operations. It is released as part of the PyroMojo monorepo; it is not a standalone Python package or binary distribution. The annotated source tag is published on GitHub; no separate GitHub Release page or package artifacts were created.

## Added

- `heapify`, `heappush`, `heappop`, `heappushpop`, and `heapreplace`.
- In-place min-heap operations on caller-owned Mojo `List[Int64]` values.
- Native Mojo tests, Python `heapq` differential compatibility tests, and deterministic randomized Int64-boundary coverage.
- Reproducible Mojo-versus-CPython benchmark harness, retained raw results, report, and charts.

## Compatibility and limitations

- Targets the supported core semantics of Python 3.12's `heapq` for signed 64-bit integer heaps.
- Empty `heappop` and `heapreplace` raise Mojo `Error("heap is empty")`; Python raises `IndexError`.
- Does not support arbitrary-precision Python integers, generic comparable types, custom comparators, key functions, public max-heap APIs, `merge`, `nlargest`, `nsmallest`, lazy iterators, or Python bindings.
- Python's standard-library `heapq` is used as a test and benchmark reference only; it is not a runtime dependency, and no CPython implementation source was copied into the Mojo implementation.

See the [library README](README.md) for API contracts, usage, complexity, development commands, and benchmark methodology/results.
