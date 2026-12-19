# CSV benchmark results

All results were produced in the pinned environment (Mojo 1.2.0 `2016d0cd`,
CPython 3.12.3 oracle) with the deterministic 50-workload dataset. Every
reported campaign passed exact byte-for-byte validation against CPython 3.12.3
before timing.

| File | Description |
|---|---|
| `baseline.json` | Pre-optimization implementation, 50 workloads × 3 runs, samples pooled across runs per workload sampling profile |
| `baseline_tables.md` | Markdown tables rendered from `baseline.json` |
| `experiment_writer_glyphs.json` | Experiment 1 (27 write workloads, 3 runs): precomputed glyphs remove per-emission `String.copy()` |
| `experiment_writer_glyphs_tables.md` | Tables for experiment 1 |
| `experiment_writer_lt_fastpath.json` | Experiment 2 (27 write workloads, 3 runs): experiment 1 + CR/LF-only lineterminator fast path |
| `experiment_writer_lt_fastpath_tables.md` | Tables for experiment 2 |
| `optimized.json` | Final implementation, full 50 workloads × 3 runs |
| `optimized_tables.md` | Markdown tables rendered from `optimized.json` |
| `memory.json` | Process peak RSS measurements (empty baselines, row growth, profile shapes, field-size sweep) |

## Validation status

| Result | Validation stream | Timing checksums | Structural check |
|---|---|---|---|
| `baseline.json` | 50/50 exact byte match (129,076,169 bytes) | stable across 3 runs; parse checksums match CPython | `validate_results.py` valid |
| `experiment_writer_glyphs.json` | 27/27 exact byte match (51,582,084 bytes) | stable across 3 runs | `validate_results.py` valid |
| `experiment_writer_lt_fastpath.json` | 27/27 exact byte match (51,582,084 bytes) | stable across 3 runs | `validate_results.py` valid |
| `optimized.json` | 50/50 exact byte match (129,076,169 bytes) | stable across 3 runs; parse checksums match CPython | `validate_results.py` valid |
| `memory.json` | Campaign cases from validated runs; custom field sweep validated in-script | n/a (run-once RSS probe) | documented schema |

## Key numbers

- Baseline: parse median speedup 0.79× (6/23 Mojo faster), write median
  0.85× (2/27 Mojo faster), overall median 0.83× (8/50).
- Optimized: parse median speedup 0.80× (6/23), write median 1.03× (15/27),
  overall median 0.90× (21/50). Parsing code was unchanged between these
  campaigns; the small parse shift (~2%) is run-to-run noise.
- Writer optimization: Mojo per-op median improvement 1.21× over baseline
  (glyph copy removal ~1.05×; newline-only fast path ~1.13× more), with
  CPython medians stable.
- Memory at 1M rows: parse peak RSS 183,756 KiB Mojo vs 511,716 KiB CPython;
  write 216,224 KiB Mojo vs 358,260 KiB CPython.

See `../../docs/BENCHMARK_RESULTS.md` for detailed tables, scaling, memory, and
limitations, and `../../docs/BENCHMARK_METHODOLOGY.md` for protocol/methodology.
