# Benchmark datasets

`workloads.bin` is generated deterministically by
`../scripts/workloads.py` / `../scripts/run_benchmarks.py` and is ignored by
Git. It contains the full benchmark matrix shared by both timing drivers:
137 workloads and roughly 100 KiB on the current workload matrix.

## Binary layout

All integers in the dataset header and framing are big-endian.

- File magic: 8 bytes `PMSBEN01`.
- Repeated workload frames until EOF:
  - `u32 body_length`
  - `body` (exactly `body_length` bytes)

Each workload body contains:

| Field | Encoding |
|---|---|
| `id` | `u32` length + UTF-8 bytes |
| `category`, `op`, `type_code`, `endian` | four bytes |
| `group`, `size_label`, `format` | length-prefixed UTF-8 strings |
| `count`, `reps`, `offset`, `param` | signed 64-bit big-endian each |
| `buffer`, `payload`, `field_types` | length-prefixed raw bytes |
| `values` | `u32` count + tagged values |

Tagged values are `int` (`0`, `u64` two's complement bits), `uint` (`1`,
`u64`), `float` (`2`, IEEE-754 binary64 bits), `bool` (`3`, one byte), and
`bytes` (`4`, length-prefixed raw bytes).

Workload definitions are fully deterministic; there is no RNG or clock input.
Both the Mojo and CPython 3.12.3 drivers decode this same file, and dataset
generation/I/O happen outside all timed sections.
