# Binascii benchmark results

Machine-readable result documents from the Phase 5 binascii benchmark campaign.
All documents record the environment, dataset SHA-256, correctness gate, timing
methodology, and per-workload statistics.

## Files

| File | Description |
|---|---|
| `baseline.json` | Pre-optimization measurements (CRC-32 per-call table implementation), 152 workloads × 5 runs. |
| `baseline_tables.md` | Markdown tables derived from `baseline.json`. |
| `optimized.json` | Post-optimization measurements (immutable `comptime StaticTuple` CRC-32 table), same 152 workloads × 5 runs. |
| `optimized_tables.md` | Markdown tables derived from `optimized.json`. |
| `optimization_comparison.json` | CRC-32 before/after table and non-CRC-32 drift statistics derived from baseline vs optimized. |

## Schema summary

Each result document contains:

- `meta`: report version, dataset path/SHA-256, workload count, runs, sampling
  profiles, driver versions, git revision/worktree, correctness gate, speedup and
  throughput definitions, timing guard description, pattern descriptions.
- `environment`: CPU, logical cores, total/available memory at start, OS,
  kernel, Mojo path/version/build note, CPython path/version, driver Python,
  Pixi availability, UTC timestamp.
- `workloads[]`: stable id, operation code/name, family, pattern, flags,
  options, `input_bytes`, `payload_bytes`, `output_bytes`, `reps`,
  `warmups_per_run`, `samples_per_run`, `latency_samples_per_run`,
  `samples_total`, `latency_samples_total`, `python` and `mojo` batch stats,
  `python_latency` and `mojo_latency` single-call stats, `per_op_ns`, `speedup`,
  `latency_ns`, `latency_speedup`, `ops_per_second`, `throughput_mib_s`,
  `output_mib_s`, and `correctness` (`exact` for every workload).
- Each stats object contains all sample values (`samples_ns`), count, median,
  min, max, mean, std, CV, quartiles, IQR, and IQR/median.

Speedup convention: `speedup = CPython median / Mojo median`; values above 1.0
mean Mojo is faster. `per_op_ns` is the batch median divided by `reps`;
`latency_ns` is the median single-call latency sample.

Validation:

```bash
/usr/bin/python3.12 libraries/binascii/benchmarks/scripts/validate_results.py \
  libraries/binascii/benchmarks/results/optimized.json
```

## Correctness

- `baseline.json`: 152/152 workloads validated byte-exact vs CPython 3.12.3.
- `optimized.json`: 152/152 workloads validated byte-exact vs CPython 3.12.3.
- Timing guard checksums and output lengths matched between drivers for every
  workload in every run.

## Interpretation notes

- The host is a laptop; 11 of 304 implementation/workload pairs showed >1.5×
  spread between per-run medians (pooled medians used; unstable workloads are
  listed by `compare_results.py`).
- Python timings include Python call/loop and timer overhead; Mojo timings
  include native call/loop and timer overhead. Tiny-input speedups are
  call-inclusive.
- `MAX_OUTPUT_BYTES` is a logical guard, not a process RSS ceiling; no memory
  ceiling is implied by these results.
