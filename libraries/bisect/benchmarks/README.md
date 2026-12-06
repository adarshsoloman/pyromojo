# Bisect benchmark methodology

Run under the Bisect Pixi project, which pins CPython 3.12.3 and Mojo 1.2.0 (`2016d0cd`):

```bash
pixi run --manifest-path libraries/bisect/pixi.toml benchmark
pixi run --manifest-path libraries/bisect/pixi.toml benchmark --smoke --output /tmp/bisect-smoke.json
```

The runner verifies that `bisect` uses the installed `_bisect` accelerator, builds a temporary native Mojo harness, then applies exact result and mutation gates before recording each timing case. It records CPU/host and OS, compiler and Python versions, deterministic seeds, workload sizes, warmups, samples, raw timings, and medians. Results default to `libraries/bisect/benchmarks/results/bisect_benchmarks.json`; the output path is configurable.

## Workloads

- **Search-only:** `bisect_left` and `bisect_right` over a prepared sorted sequence with query values near the beginning, middle, and end, plus random and duplicate-heavy distributions.
- **Single insertion:** one `insort_left` or `insort_right` per timing sample, each against a fresh copy of the same prepared sequence. The copy is outside the timed region.
- **Repeated insertion:** a batch of insertions into one evolving list per sample. Each sample starts from an equivalent prepared copy outside timing.

The full matrix uses multiple sequence sizes; insertion is capped at smaller sizes than search because each insertion shifts list elements. `--smoke` uses a small subset for checking the runner rather than drawing performance conclusions.

## Timing boundaries and correctness

Both implementations time only the API loop with `perf_counter_ns`. Mojo process startup, binary build, request encoding/decoding, and list preparation/copying are outside the timed region. The Mojo harness and Python runner use the same initial values, query values, and operation sequences. Search indices and insertion indices/final lists are compared exactly outside timings; timed checksums are also compared. Search and insertion medians remain separate; no aggregate speedup is reported.

The benchmark is Int64-only, matching its binary transport. It does not measure generic `Float64`, `String`, custom comparable, or unsupported key-callable behavior. Benchmark results are host- and workload-specific and should not be described as universal speedups.
