# CSV benchmark dataset

`workloads.bin` is generated deterministically by exact CPython 3.12.3 and is
gitignored (not committed). Definitions and seeds live in
`../scripts/workloads.py`; generation is done by
`../scripts/generate_dataset.py`.

```bash
/usr/bin/python3.12 libraries/csv/benchmarks/scripts/generate_dataset.py \
  libraries/csv/benchmarks/datasets/workloads.bin
```

Current generated dataset: **50 workloads**, **129,535,095 bytes** on disk
(sum of payload bytes 129,528,282). Largest payload ~25.3 MiB parse text
(1,000,000 rows) and ~37 MB write row payload (1,000,000 rows).

## Binary format

All integers are big-endian.

```text
magic                  8 bytes "PMC5SV01"
payload_count          u32
repeat payload_count:
  payload_len          u32
  payload_bytes        payload_len bytes
workload_count         u32
repeat workload_count:
  id_len               u32
  id                   UTF-8 bytes
  profile_len          u32
  profile              UTF-8 bytes
  op                   u8 (1 = parse_csv, 2 = write_csv)
  flags                u8 (1 quotechar present, 2 escapechar present,
                          4 doublequote, 8 skipinitialspace, 16 strict)
  delimiter            u32 len + UTF-8
  quotechar            u32 len + UTF-8
  escapechar           u32 len + UTF-8
  lineterminator       u32 len + UTF-8
  quoting              i64
  field_size_limit     i64
  reps                 i64
  warmups              i64
  samples              i64
  payload_index        i64
  row_count            i64
  seed                 i64
  input_bytes          i64 (semantic input bytes)
```

Parse payloads are complete UTF-8 CSV text. Write payloads encode input rows:
`u32 row_count`, then per row `u32 field_count`, then each field as
`u32 utf8_len + UTF-8 bytes`.

## Workload families and deterministic generation

Fixed seeds in `scripts/workloads.py`:

- parse scaling mixed: `0x5C510001`
- parse profiles/options: `0x5C510002`
- write scaling simple: `0x5C520001`
- write profiles/options: `0x5C520002`

Rows are generated from deterministic profile functions (`iter_rows`) using
fixed seeds and row counts. Parsing payloads are serialized once with
CPython 3.12.3's `csv.writer` under the same dialect, so both drivers receive
byte-identical valid inputs. Write payloads are encoded directly from the same
logical row generators. Identical payload objects are deduplicated in the
payload table.

Families:

- **Parse scaling (9):** `mixed` profile at 10, 100, 1,000, 10,000, 50,000,
  100,000, 250,000, 500,000 and 1,000,000 rows.
- **Parse profiles/options (14):** simple, numeric, wide (24 fields), narrow
  (1 field), long fields, quoted, escaped (`QUOTE_NONE` + escapechar),
  embedded newline, Unicode, `skipinitialspace`, strict, `;` delimiter,
  Unicode delimiter/quote with `QUOTE_ALL`, and field limit 128.
- **Write scaling (9):** simple 3-field rows at 10, 100, 1,000, 4,000, 10,000,
  50,000, 100,000, 250,000, 500,000 and 1,000,000 rows.
- **Write profiles/options (18):** delimiter-containing, quote-containing,
  newline/CRLF, Unicode, empty fields, wide rows, tricky mixed rows under
  minimal/all/`doublequote=False`/`QUOTE_NONE`/no-quotechar, escaped
  `QUOTE_NONE`, LF and multi-character (`XYZ`) lineterminators, space
  delimiter + `skipinitialspace`, and Unicode delimiter/quote/escape controls.

Sampling profiles depend on row count (small workloads use repetitions to
reduce timer noise; large workloads use 1 rep with 3–5 samples; 3 independent
driver runs pool samples). See `../README.md` and
`../../docs/BENCHMARK_METHODOLOGY.md`.
