# Benchmark results

- `baseline.json` — machine-readable pooled results (raw per-sample timings,
  medians, min/max, quartiles/IQR, mean/std/CV, per-op/per-unit times,
  throughput, speedups, environment metadata, and correctness status).
- `baseline_tables.md` — generated Markdown tables rendered from `baseline.json`
  by `../scripts/compare_results.py`.
- `memory.json` — process-level peak RSS measurements from
  `../scripts/measure_memory.py`, one fresh child process per implementation.

Regenerate the tables without re-running timings:

```bash
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/compare_results.py \
  libraries/struct/benchmarks/results/baseline.json \
  --output libraries/struct/benchmarks/results/baseline_tables.md
```

Validate the result document:

```bash
/usr/bin/python3.12 libraries/struct/benchmarks/scripts/validate_results.py \
  libraries/struct/benchmarks/results/baseline.json
```
