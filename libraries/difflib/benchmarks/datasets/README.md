# Benchmark datasets

`workloads.bin` is generated deterministically by
`../scripts/workloads.py` and is not committed. Run the benchmark orchestrator
to recreate it:

```bash
python ../scripts/run_benchmarks.py
```

The same file is read by both timing drivers, so the Mojo and CPython
implementations always receive byte-identical inputs.

## Determinism

All randomness comes from a small Lehmer generator defined in `workloads.py`
(modulus `2^31 - 1`, multiplier `48271`) with per-workload seeds. The generator
does not depend on Python's `random` module internals, so the byte stream is
stable across CPython versions.

## Format

The file is big-endian:

- 8-byte magic `PMDFB001`.
- A sequence of frames. Each frame is `u32 length` followed by a body.

Each body contains, in order:

| Field | Type |
|---|---|
| workload id | `u32 length` + UTF-8 bytes |
| category code | `u8` (1 construct … 11 context) |
| value kind | `u8` (0 int, 1 alphabet char, 2 text line) |
| scenario | `u8` (0 cold, 1 reuse, 2 cached) |
| flags | `u8` (bit0 junk, bit1 autojunk, bit2 CRLF, bit3 no final newline) |
| context `n` | `i64` |
| repetitions per sample | `i64` |
| close-match cutoff | `f64` |
| junk token | `i64` |
| `a`, `b`, `a2`, `word` | `u32 count` + `count × i64` |
| possibilities | `u32 count`, then `u32 tokens` + `tokens × i64` per candidate |
| `fromfile`, `tofile`, `fromfiledate`, `tofiledate`, `lineterm` | `u32 length` + UTF-8 bytes |

Character and close-match workloads store alphabet indices into
`["a", "b", "c", " ", "é", "🙂"]`; text workloads store line identifiers that
both drivers format identically (`"<id>\n"`, optional CRLF and missing final
newline).
