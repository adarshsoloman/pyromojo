# Benchmark datasets

`workloads.bin` is generated deterministically by `../scripts/generate_dataset.py`
under the exact CPython 3.12.3 oracle (`/usr/bin/python3.12`) and is not
committed. Run the benchmark orchestrator (or the generator directly) to recreate
it:

```bash
/usr/bin/python3.12 libraries/base64/benchmarks/scripts/generate_dataset.py \
  libraries/base64/benchmarks/datasets/workloads.bin
```

Both timing drivers read the same file, so the Mojo 1.2.0 and CPython 3.12.3
implementations always receive byte-identical inputs. Valid encoded inputs for
decoder workloads are produced by CPython 3.12.3's standard-library `base64`
module during generation; they are not regenerated inside a timed region.

## Determinism

All random payloads come from a small Lehmer generator defined in
`../scripts/workloads.py` (modulus `2^31 - 1`, multiplier `48271`) with seeds
derived from the payload size. Other patterns are fixed byte sequences (zeros,
repeated, sequential, text-like, spaces). The generator does not depend on
Python's `random` module internals, so the byte stream is stable across CPython
versions.

## Format

The file is big-endian (`>`) with 8-byte magic `PMB64B01`:

- `u32 payload_count`, followed by `payload_count` blobs of the form
  `u32 length` + raw bytes. Identical inputs are stored once and referenced by
  index (for example, raw random payloads shared by all encoder workloads, and
  the identical standard Base64 encoded payloads shared by `b64decode` and
  `standard_b64decode`).
- A sequence of workload frames, each `u32 frame_length` followed by a body.

Each workload body contains, in order:

| Field | Type | Notes |
|---|---|---|
| workload id | `u32 length` + UTF-8 | stable identifier used in driver output |
| codec | `u8` | 0 base16, 1 base32, 2 base32hex, 3 base64, 4 multiline, 5 base85, 6 ascii85 |
| operation | `u8` | 1–18 mirroring the public API / test CLI opcodes |
| pattern | `u8` | 0 random, 1 zeros, 2 repeated, 3 sequential, 4 text, 5 spaces |
| flags | `u8` | bit0 validate, bit1 casefold, bit2 pad, bit3 foldspaces, bit4 adobe, bit5 ignorechars, bit6 altchars, bit7 map01 |
| reps | `i64` | operations per timed sample |
| warmups | `i64` | warm-up batches per driver run |
| samples | `i64` | timed samples per driver run |
| wrapcol | `i64` | Ascii85 wrap column |
| size | `i64` | raw payload size metadata (before encoding) |
| input index | `i64` | index into the payload table (operand bytes for the workload) |
| altchars | blob | UTF-8/latin-1 option bytes (empty unless bit6) |
| map01 | blob | option bytes (empty unless bit7) |
| ignorechars | blob | option bytes (empty unless bit5) |

The `size` field is the raw payload size used for throughput reporting, even
for decoder workloads whose operand is the encoded bytes.

## Sampling profiles

`../scripts/workloads.py` records per-workload sampling parameters based on raw
payload size:

| Raw size | Reps per sample | Warm-ups per run | Samples per run |
|---|---:|---:|---:|
| ≤ 16 B | 4096 | 5 | 7 |
| ≤ 256 B | 512 | 5 | 7 |
| ≤ 4 KiB | 64 | 5 | 7 |
| ≤ 64 KiB | 4 | 5 | 7 |
| ≤ 1 MiB | 1 | 2 | 5 |
| ≤ 8 MiB | 1 | 1 | 3 |

The orchestrator runs each driver 3 times by default and pools samples, so
every reported workload has `samples × runs` samples (21 for ≤4 KiB, 15 for
1 MiB, 9 for 8 MiB).
