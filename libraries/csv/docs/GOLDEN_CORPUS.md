# Golden corpus — `csv` v0.1.0

## 1. Location and artifacts

| File | Purpose |
|---|---|
| `libraries/csv/tests/vectors/generate_vectors.py` | Deterministic generator; must run under exact CPython 3.12.3; supports `--check` drift mode |
| `libraries/csv/tests/vectors/golden_cases.json` | Version-controlled CPython 3.12.3 behavioral observations (874 cases) |

The corpus contains observed behavior only. No CPython source code is copied.
The generator never imports or runs the native Mojo implementation.

## 2. Format

Top-level metadata:

```json
{
  "format": "pyromojo-csv-golden-v1",
  "oracle": {"implementation": "CPython", "version": "3.12.3"},
  "generated": {
    "parse_seed": 1592590337,
    "parse_count": 100,
    "write_seed": 1592590338,
    "write_count": 60
  },
  "case_count": 874,
  "cases": [...]
}
```

Each case contains:

- `id` — unique deterministic identifier (prefix and sequence number).
- `op` — `parse`, `write`, `get_dialect`, or `list_dialects`.
- `scope` — `supported` (862) or `unsupported_quoting` (12).
- `dialect` — all dialect fields + `field_size_limit` for parse/write cases.
- `request` — exact text, rows, or dialect name.
- `oracle` — exact CPython 3.12.3 observation:
  - success: `rows`, `text`, `dialect`, or `names`;
  - error: `status`, `error_type`, `error_name`, `message`.

The document contains no timestamp, host name, path, or other
environment-dependent value; regeneration on the same exact CPython 3.12.3
produces byte-identical output.

## 3. Case inventory

| Dimension | Count |
|---|---:|
| Total cases | 874 |
| Handcrafted cases | 714 |
| Seeded generated cases | 160 (100 parse, 60 write) |
| Supported-scope cases | 862 |
| Unsupported-quoting scope markers | 12 |
| Oracle accepted cases | 706 |
| Oracle rejected cases | 168 |
| Supported accepted / rejected | 695 / 167 |
| Parse cases | 452 (341 accepted, 111 rejected) |
| Write cases | 413 (361 accepted, 52 rejected) |
| `get_dialect` cases | 8 (3 accepted, 5 rejected) |
| `list_dialects` cases | 1 (accepted) |
| Oracle error types | `_csv.Error` 140, `builtins.TypeError` 27, `builtins.ValueError` 1 |

Coverage categories in the handcrafted corpus:

- Dialect queries: `excel`, `excel-tab`, `unix`, unknown, empty, wrong case,
  whitespace-padded, Unicode name; built-in list order.
- Basic parser rows: empty input, lone/combined CR/LF/CRLF, blank lines,
  trailing delimiters, leading/trailing empty fields, NUL and control bytes,
  Unicode, astral characters, combining marks.
- Quoting: quoted/unquoted fields, embedded delimiter/newline/CRLF, doubled
  quotes, quotes in unquoted fields, characters after closing quote,
  unterminated quotes, strict and non-strict modes.
- `doublequote=False` with and without escapechar and strict.
- Escapes: escaped delimiter/quote/escape/LF/CR/CRLF, escape at EOF (literal
  newline), continuation across escaped newlines, strict EOF variants.
- `skipinitialspace` across fields, first field, tabs, quotes, escapes.
- `QUOTE_NONE` reader configurations with/without quotechar and escapechar.
- Reader ignores dialect `lineterminator` for CR/LF/CRLF splitting.
- Unicode/astral/combining custom delimiter, quotechar, and escapechar
  (including equal control characters).
- Field-size limits 0..3 across empty/ASCII/astral fields, 1024/1025
  boundaries, negative limit.
- Invalid dialect configurations for delimiter, quotechar, escapechar,
  quoting range, and missing quotechar with enabled quoting (parse + write).
- Unsupported quoting modes 2/4/5 as explicit scope-rejection markers.
- Writer: empty rows list, empty rows, empty/single-empty/multiple-empty
  fields, 24 base row shapes × 10 quoting/options combinations, space
  delimiter + `skipinitialspace` rules, custom/empty/multi-character line
  terminators and terminator characters in fields, `QUOTE_NONE` escaping and
  missing-escapechar errors, Unicode/astral/combining fields and controls.
- Seeded generated parse/write cases using dedicated deterministic seeds and
  dialect/input alphabets covering ASCII, controls, newline, and Unicode.

### Unsupported-mode scope markers

The 12 `unsupported_quoting` cases record real CPython observations for modes
2/4/5 while asserting that the native v0.1.0 API rejects them with `value:`.
The `QUOTE_NONNUMERIC` parse case uses quoted fields so the oracle's success
result remains representable as UTF-8 strings in the test wire protocol; this
is a test-framing constraint, not a claim of numeric-mode support. One
escaped-field `QUOTE_NONNUMERIC` case exposes CPython's `ValueError` numeric
conversion failure, which the native API also rejects early with `value:`.

## 4. Drift check

```bash
/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check
```

Expected output:

```text
874 cases, drift check clean
```

`--check` regenerates the corpus in memory under exact CPython 3.12.3 and
compares the complete serialized bytes with `golden_cases.json` without
writing the file. Any difference fails loudly. Running the generator through
any interpreter other than 3.12.3 fails before generation. The library runner
`libraries/csv/tests/run_tests.py` invokes this check on every run, and
`test_golden_vectors.py` verifies both the drift check and the full native
and live-oracle comparison.

## 5. Regeneration policy

Do not regenerate or overwrite the corpus to hide a native failure. Regenerate
only when CPython 3.12.3 independently demonstrates that a stored observation
is wrong or when an approved scope/test change alters the case set; review
the diff before accepting it. In Phase 3, no stored golden behavior was
rewritten to accommodate the native implementation.
