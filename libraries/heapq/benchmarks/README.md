# Heapq Benchmarks

Run from the repository root with CPython 3.12 for the project compatibility target. The runner invokes the pinned Mojo 1.2.0 compiler through its verified venv launcher:

```bash
python3.12 libraries/heapq/benchmarks/run_benchmarks.py
```

The default run covers batch workloads for all five public Heapq operations plus an additional `heappush_then_pop` comparison, as well as prepared-heap single-call timings for `heappush`, `heappop`, `heappushpop`, and `heapreplace`. It uses six sizes (`10` through `1,000,000`) and six deterministic distributions. It builds an in-process Mojo harness and a separate Heapq CLI, then writes `results/raw_results.json`, `results/report.md`, `results/runtime.svg`, and `results/speedup.svg`.

A smaller smoke run can select supported sizes/distributions and skip the separate CLI measurements:

```bash
python3.12 libraries/heapq/benchmarks/run_benchmarks.py \
  --sizes 10 100 --distributions random duplicate-heavy --skip-cli \
  --output-dir /tmp/heapq-benchmark-smoke
```

## Measurement boundaries

- **Mojo native:** `std.time.perf_counter_ns()` encloses only the API batch or individual public call. Process startup, payload decoding, list creation/copying, initial heap preparation (where applicable), and response encoding are excluded. Every warmup/sample creates a fresh input state.
- **Python:** `time.perf_counter_ns()` encloses only the equivalent `heapq` batch or individual call. Fresh list copies and initial heap setup are excluded. Run under CPython 3.12 to match the compatibility target; the exact version is recorded.
- **CLI:** Separate end-to-end latency includes process startup, request frame construction, input parsing, API execution, response framing, and response decoding. For operations other than `heapify`, the benchmark sends an initial `heapify` followed by one target operation; CLI figures therefore include state initialization and are not pure operation timings.
- **Compilation:** Native and CLI build durations are recorded separately and never included in warm runtime measurements. The output binary is fresh, but the compiler's internal caches are not cleared; these are not guaranteed cold-cache compile times.
- Both runtimes receive the same seeded Int64-compatible base and incoming values. Returned values are replayed and compared exactly outside the timed region; final logical contents and heap invariants are validated before a timing record is accepted. Heap-array layouts need not match.
- `heappush_then_pop` times N consecutive push/pop pairs on a maintained heap, to compare against N calls to `heappushpop`; it is benchmark-only and not exported by the library.

Batch warmup/sample counts adapt to size: 5/25 through N=1,000; 5/15 through N=10,000; 2/7 through N=100,000; and 1/3 at N=1,000,000. Single-call cases use 5/25 samples except N=1,000,000 (5/15), with heap setup outside the timed region. All samples are retained in raw JSON.

The runner pins itself and child processes to one available CPU where Linux affinity APIs permit it. It does not require non-standard Python packages. No production Heapq code is changed by running benchmarks.
