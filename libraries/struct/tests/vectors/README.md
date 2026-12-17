# Struct golden test vectors

This directory contains the deterministic golden corpus for the native Mojo
`struct` port, generated and drift-checked against the exact CPython 3.12.3
interpreter at `/usr/bin/python3.12`.

## Contents

- `generate_vectors.py` — builds `golden_cases.json` in generation mode, or
  verifies the checked-in corpus in `--check` mode. It never imports the Mojo
  implementation. It calls the independent reference runner under the exact
  oracle and records the oracle version, executable, and `struct.py` module
  filename (not a host-specific absolute stdlib path).
- `golden_cases.json` — 213 CPython-generated cases with schema version 1,
  generator seed (`20261230`), per-case identity/category/op/format/values,
  buffer hex, offset, deviation marker, notes, raw oracle expected result, and
  normalized error category when the oracle rejects the input. Phase 3 supplied
  208 cases; Phase 4 added five review/zero-length Pascal cases.

## Schema

Each case record contains:

- `id`, `index`, `label`, `category`
- `op` (one of the module or `StructFormat` operations)
- `format`, `values`, `buffer_hex`, `offset`, `seed`
- `deviation`, `notes`
- `expected`: exact oracle result (`ok` plus `value` or error type/message)
- `expected_category`: normalized CPython error category for rejected inputs

Categories cover integer, float, bool, string/Pascal, padding, parsing, repeated
fields, offsets, buffers, iteration, errors, and documented deviations.

## Commands

```bash
# Regenerate the corpus with the exact oracle
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py

# Drift check used by scripts/run_library_tests.py struct
/usr/bin/python3.12 libraries/struct/tests/vectors/generate_vectors.py --check
```

A drift failure means either the generator inputs changed or the exact oracle
result changed. Do not hand-edit `golden_cases.json`; regenerate it or fix the
underlying implementation/input definition. Differential tests compare the
Mojo implementation against these stored oracle results and re-verify them
against the exact interpreter.

See [`../python_compat/README.md`](../python_compat/README.md) for the full
differential harness and [`../../docs/PHASE3_REPORT.md`](../../docs/PHASE3_REPORT.md)
for the validation report.
