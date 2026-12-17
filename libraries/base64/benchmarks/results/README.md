# Benchmark results

Machine-readable results and generated tables for the Stage 5 base64 benchmark
campaign. Baseline and optimized files are kept separate; the baseline was
never overwritten.

| File | Contents |
|---|---|
| `baseline.json` | Scalar baseline: 200 workloads, 3 runs, exact CPython 3.12.3 validation before timing. |
| `baseline_tables.md` | Markdown tables rendered from `baseline.json`. |
| `optimized.json` | Final implementation after Stage 5 optimization experiments: same 200 workloads, 3 runs, exact validation. |
| `optimized_tables.md` | Markdown tables rendered from `optimized.json`. |
| `memory.json` | Process-level peak RSS for one full timing-driver run per implementation (fresh processes). |
| `experiment_b64_decode_fastpath.json` | Experiment 1 (first iteration): table-based clean-quad Base64 decode fast path, targeted `decode` subset. |
| `experiment_b64_decode_arith.json` | Experiment 1 (final iteration): branchless arithmetic Base64 decode fast path, targeted `b64` subset. |
| `experiment_b64_encode_unroll.json` | Experiment 2: unrolled 3-byte Base64 encode groups, targeted `b64-encode` subset. |
| `experiment_b64_encode_unroll_encodebytes.json` | Intermediate `encodebytes` measurement after only the Base64 encode change. |
| `experiment_b64_encode_arith.json` | Experiment 5: arithmetic Base64 alphabet mapping, targeted `b64-encode` subset. |
| `experiment_multiline_direct_append.json` | Experiment 3: direct chunk append in `encodebytes`, targeted `encodebytes` subset. |
| `experiment_b16_decode_arith.json` | Experiment 4: single-pass arithmetic Base16 decode, targeted `b16-decode` subset. |
| `experiment_permissive_decode_fast.json` | Experiment 6: permissive streaming Base64 fast path, targeted `decodebytes` subset. |
| `experiment_permissive_decode_whitespace.json` | Experiment 6: permissive streaming fast path on the whitespace Base64 option workload. |

Each JSON document records metadata, the environment, per-workload inputs,
options, sample counts, pooled statistics (median, min, max, mean, std, CV,
quartiles/IQR), throughput, speedup (`CPython median ÷ Mojo median`), and
`correctness: exact`. See [`../../docs/PERFORMANCE_REPORT.md`](../../docs/PERFORMANCE_REPORT.md)
for analysis and [`../../docs/PERFORMANCE_CHECKLIST.md`](../../docs/PERFORMANCE_CHECKLIST.md)
for the verification checklist.

Validation of the result documents (structural checks, no re-timing):

```bash
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/validate_results.py \
  libraries/base64/benchmarks/results/optimized.json
```

Regenerate Markdown tables:

```bash
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/compare_results.py \
  libraries/base64/benchmarks/results/optimized.json \
  --output libraries/base64/benchmarks/results/optimized_tables.md
```
