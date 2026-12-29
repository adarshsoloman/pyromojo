# Benchmark datasets

`workloads.bin` is generated deterministically by `../scripts/generate_dataset.py`
under the exact CPython 3.12.3 oracle (`/usr/bin/python3.12`) and is not
committed. Run the benchmark orchestrator (or the generator directly) to recreate
it:

```bash
/usr/bin/python3.12 libraries/binascii/benchmarks/scripts/generate_dataset.py \
  libraries/binascii/benchmarks/datasets/workloads.bin
```

Both timing drivers read the same file, so the Mojo 1.2.0 and CPython 3.12.3
implementations always receive byte-identical inputs. Valid encoded operands for
decoder workloads (hex, Base64, QP, UU) are produced by CPython 3.12.3's
standard-library `binascii` during generation; they are not regenerated inside a
timed region.

Reference dataset (captured for the Phase 5 campaign):

- Workloads: 152
- File size: 5,679,002 bytes
- SHA-256: `070c8992e22d891eba347bef265a0077f0aa181341f340fc392df5f9e5a627f0`

## Determinism

Random payloads come from a small Lehmer generator defined in
`../scripts/workloads.py` (modulus `2^31 - 1`, multiplier `48271`) with seeds
derived from the payload size. Other patterns are fixed byte sequences:
printable ASCII text, valid multi-byte UTF-8 sequences, control/high bytes,
and QP-escaping characters. The generator does not depend on Python's `random`
module internals, so the byte stream is stable across CPython versions.

Decode operands are derived from the same deterministic payload patterns:

- Hex decode inputs: lowercase `hexlify` of a payload of length `input_size/2`,
  giving exactly `input_size` operand bytes.
- Base64 decode inputs: canonical no-newline Base64 of `3*(input_size/4)` bytes,
  giving exactly `input_size` operand bytes.
- QP decode inputs: `b2a_qp` output of a payload of `input_size` bytes, padded or
  truncated to exactly `input_size` bytes (lenient decode accepts the boundary).
- UU decode inputs: standard `b2a_uu` line for a 16-byte or 45-byte payload
  (operand lengths 26 and 62 bytes), respecting the 45-byte per-call API limit.
- Encode/checksum inputs: raw payload bytes of the requested size.

## Format

The file is big-endian (`>`) with 8-byte magic `PMBIN001`:

- `u32 payload_count`, followed by `payload_count` blobs of the form
  `u32 length` + raw bytes. Identical operands are stored once and referenced by
  index.
- A sequence of workload frames, each `u32 frame_length` followed by a body.

Each workload body contains, in order:

| Field | Type | Notes |
|---|---|---|
| workload id | `u32 length` + UTF-8 | stable identifier used in driver output |
| operation | `u8` | 1 b2a_hex, 2 hexlify, 3 b2a_hex_sep, 4 a2b_hex, 5 unhexlify, 6 b2a_base64, 7 a2b_base64, 8 b2a_uu, 9 a2b_uu, 10 b2a_qp, 11 a2b_qp, 12 crc32, 13 crc_hqx |
| pattern | `u8` | 0 random, 1 ascii, 2 utf8, 3 nonprintable, 4 escaping |
| flags | `u8` | bit0 newline, bit1 strict, bit2 quotetabs, bit3 istext, bit4 header, bit5 backtick, bit6 sep present |
| reserved | `u8` | zero |
| reps | `i64` | operations per timed batch sample |
| warmups | `i64` | warm-up batches per driver run |
| samples | `i64` | timed batch samples per driver run |
| latency samples | `i64` | single-call latency samples per driver run (31) |
| size | `i64` | operand input bytes (`len(data)`) |
| payload bytes | `i64` | logical raw payload bytes used to derive the operand |
| option1 | `i64` | `bytes_per_sep` for hex separator or CRC initial value |
| option2 | `i64` | separator byte when bit6 is set |
| input index | `i64` | index into the payload table |

## Sampling profiles

`../scripts/workloads.py` records per-workload sampling parameters based on
operand input size:

| Input size | Reps per sample | Warm-ups per run | Batch samples/run | Latency samples/run |
|---|---:|---:|---:|---:|
| ≤ 16 B | 4096 | 5 | 7 | 31 |
| ≤ 256 B | 512 | 5 | 7 | 31 |
| ≤ 4 KiB | 64 | 5 | 7 | 31 |
| ≤ 64 KiB | 4 | 5 | 7 | 31 |
| ≤ 1 MiB | 1 | 2 | 5 | 31 |

The orchestrator runs each driver 5 times by default and pools samples, so
every reported workload has 35 batch samples (25 for 1 MiB) and 155 single-call
latency samples in the reported result documents.
