# Differential testing — `csv` v0.1.0 (Phase 3 executed)

This document describes the executed Phase 3 differential harness that
validates the native `mojo_csv` implementation against exact **CPython
3.12.3**. All results below were produced in the environment recorded in
[`PHASE_3_REPORT.md`](PHASE_3_REPORT.md).

## 1. Oracle and environment requirements

| Component | Value used |
|---|---|
| Behavioral oracle | `/usr/bin/python3.12` — CPython **3.12.3** |
| Oracle check | `sys.version_info[:3] == (3, 12, 3)`; fails loudly otherwise |
| Pytest driver | `.venv/bin/python` — Python 3.13.14 (orchestration only) |
| Mojo compiler | `.pixi/envs/default/bin/mojo` — **1.2.0 (`2016d0cd`)** |
| `MODULAR_HOME` | `$PWD/.pixi/envs/default/share/max` |
| Ruff | `.venv/bin/ruff` — 0.17.4 |
| Pixi CLI | unavailable (`pixi: not found`) — no Pixi validation claimed |

The pytest driver never computes expected CSV behavior. The oracle is always
launched as a separate subprocess using the literal `/usr/bin/python3.12`
path. The oracle process refuses to run on any other interpreter, so a
Python 3.13 fallback cannot silently occur. The system `mojo` on `PATH` is
never used.

## 2. Harness architecture

```text
libraries/csv/tests/
├── python/
│   ├── cli/csv_cli.mojo          # private framed development CLI (Phase 2)
│   ├── csv_smoke_support.py      # framed request encoders + CLI runner
│   ├── csv_oracle.py             # CPython 3.12.3 reference execution core
│   ├── csv_oracle_runner.py      # framed oracle subprocess (exact 3.12.3)
│   ├── csv_diff_support.py       # outcomes, comparison, error-category mapping
│   ├── conftest.py               # pinned toolchain/oracle check + CLI fixture
│   ├── test_smoke.py             # 6 Phase 2 smoke tests
│   ├── test_golden_vectors.py    # golden drift + full golden differential
│   ├── test_differential.py      # targeted handcrafted differential cases
│   ├── test_randomized.py        # seeded parse/write/valid/malformed campaigns
│   ├── test_metamorphic.py       # round-trip, quoting, newline, determinism
│   └── test_adversarial.py       # malformed CLI frames and failure isolation
└── vectors/
    ├── generate_vectors.py       # exact-3.12.3 golden generator + --check
    └── golden_cases.json         # 874 deterministic CPython observations
```

### 2.1 Framing protocol

The same binary-safe framed protocol defined in Phase 2 is reused by the
oracle runner:

- Request: `u32 body_len` + body. Common dialect header: `op u8`,
  `flags u8`, length-prefixed UTF-8 `delimiter`, `quotechar`, `escapechar`,
  `lineterminator`, `i64 quoting`, `i64 field_size_limit`.
- Flags: `1` quotechar present, `2` escapechar present, `4` doublequote,
  `8` skipinitialspace, `16` strict.
- Operations: `1` parse, `2` write, `3` get_dialect, `4` list_dialects.
- Response: `u32 frame_len`, `status u8` (`0` ok / `1` error),
  `u32 payload_len`, payload.
- Success payloads use the native wire encoding (rows/field strings, output
  text, dialect fields, dialect names). Native errors are raw UTF-8 Mojo error
  strings; oracle errors are UTF-8 JSON records containing Python exception
  type/name/message.

Length prefixes keep empty strings, NUL bytes, CR/LF, quotes, delimiters, and
non-ASCII UTF-8 content unambiguous.

### 2.2 Native invocation

Each pytest module sends a batch of request frames to one compiled native CLI
process through stdin and parses all response frames from stdout. Session
fixture `csv_cli_binary` builds the CLI with pinned Mojo 1.2.0 and
`MODULAR_HOME`. The helpers assert exit code 0, no stderr output, one response
frame per request, and exact payload decoding.

### 2.3 Oracle invocation

`csv_oracle.py` executes CPython `csv.reader`/`csv.writer` over
`io.StringIO` with explicit equivalent dialect kwargs:

- Parse: `io.StringIO(text, newline="")`, all dialect kwargs passed
  explicitly, and `csv.field_size_limit(limit)` set/restored in `finally`.
- Write: `io.StringIO(newline="")`, `csv.writer` with explicit kwargs,
  `writerow` per row, then `getvalue()`.
- Queries: `csv.get_dialect` / `csv.list_dialects` mapped to the native
  response representation.

`csv_oracle_runner.py` reads framed requests from stdin and emits framed
responses on stdout. The pytest driver launches it with literal
`/usr/bin/python3.12`. The generator imports the same reference core directly
under exact CPython 3.12.3.

## 3. Comparison semantics

For every differential request the harness compares:

1. **Acceptance/rejection parity.** Native and oracle must both succeed or
   both fail.
2. **Exact output.** Successful parse results compare exact
   `list[list[str]]`; successful writes compare exact Unicode text (and the
   protocol transports the exact UTF-8 bytes); dialect queries compare all
   attributes; `list_dialects` compares exact order.
3. **Error category parity.** Because Python exception classes/messages are an
   explicit v0.1.0 deviation, a failure compares the documented native
   category prefix against the oracle failure instead of requiring message
   equality.

Error-category mapping (`csv_diff_support.expected_error_category`):

| Operation | Oracle observation | Required native prefix |
|---|---|---|
| `parse` | `_csv.Error: field larger than field limit ...` | `limit:` |
| `parse` | other `_csv.Error` (strict/EOF/syntax) | `parse:` |
| `parse` | `TypeError`/`ValueError` from dialect configuration | `dialect:` |
| `write` | `_csv.Error` (escaping / single-empty-field / space-delimiter) | `value:` |
| `write` | `TypeError`/`ValueError` from dialect configuration | `dialect:` |
| `get_dialect` | unknown dialect error | `dialect:` |

Unsupported quoting modes `QUOTE_NONNUMERIC=2`, `QUOTE_STRINGS=4`, and
`QUOTE_NOTNULL=5` are outside v0.1.0 runtime support. For those cases native
`parse_csv`/`write_csv` must reject with `value:`; the oracle observation is
recorded separately and is not treated as a compatibility match.

## 4. Test suites executed

| File | Tests | What is verified |
|---|---:|---|
| `test_smoke.py` (Phase 2) | 6 | Existing framed smoke contract, binary-safe protocol, CLI framing errors |
| `test_golden_vectors.py` | 2 | Drift check with exact 3.12.3; live oracle matches stored golden; native matches all 874 cases (862 supported + 12 scope rejections) |
| `test_differential.py` | 4 | Default field-limit boundaries (131072/131073, astral code points); documented CPython quirks; unsupported modes; dialect query/validation order |
| `test_randomized.py` | 4 | Seeded raw parse (1,200), write (800), valid round-trip (300 workflows), guaranteed malformed (400) |
| `test_metamorphic.py` | 4 | Write→parse round-trip (120), `QUOTE_ALL` equivalence (60), CR/LF/CRLF equivalence (60), repeated-request determinism |
| `test_adversarial.py` | 3 | Malformed/truncated/oversized CLI frames, invalid UTF-8 request rejection, error isolation, repeated quotes/escapes, 2,000-field/row inputs |

Executed count: **23 Python tests pass** (6 smoke + 17 Phase 3) and **24
native Mojo tests pass**.

## 5. Deterministic campaign parameters

| Campaign | Seed | Cases | Guarantee |
|---|---:|---:|---|
| Golden generated parse | `0x5EED1001` | 100 | Deterministic generated inputs; may be accepted or rejected |
| Golden generated write | `0x5EED1002` | 60 | Deterministic generated rows/dialects |
| Raw parse differential | `0xC5A1` | 1,200 | Random dialect/input; acceptance or rejection compared |
| Write differential | `0xC5A2` | 800 | Random rows/dialects; exact output or category compared |
| Valid round-trip | `0xC5A3` | 300 | Guaranteed-valid dialect/rows; writer output then parse comparison |
| Malformed strict | `0xC5A4` | 400 | Guaranteed rejection: unterminated quote (134), bad after quote (133), field-limit exceeded (133) |
| Metamorphic round-trip | `0x4E7A` | 120 | Guaranteed writer/parser round trip in documented domain |
| Quote-all equivalence | `0x4E7A + 1` | 60 | Minimal vs all quoting parse to the same rows |
| Line-ending equivalence | `0x4E7B` | 60 | LF/CR/CRLF/no-trailing parse equivalently |

Every randomized failure message includes seed, case index, dialect, and
input/rows; no unordered iteration or timing-dependent data is used.

## 6. Correctness-gate and failure policy

Every golden/randomized/metamorphic/adversarial case passes through the same
comparison gate before it counts as a pass. The harness rejects:

- native/oracle accept-reject differences;
- any row, field, output-text, dialect-attribute, or ordering difference;
- missing/extra/malformed response frames;
- non-zero CLI exit status or any stderr output;
- wrong deterministic error prefix.

No production compatibility defect was discovered during Phase 3. Harness
domain issues fixed while developing the tests (none required production
changes):

1. The oracle failure-frame encoder rejects non-string parsed fields because
   the native parse response wire format carries UTF-8 strings only. The
   unsupported `QUOTE_NONNUMERIC` golden case uses quoted fields so the oracle
   success rows remain string-representable; native must still reject mode 2
   with `value:`.
2. Valid round-trip property domains exclude writer cases that CPython itself
   rejects (single empty-field row under `QUOTE_NONE`), custom line
   terminators not recognized by the reader, and ambiguous
   escapechar-equals-delimiter configurations. Those cases remain covered by
   differential output/error tests and the golden corpus.
3. Guaranteed-malformed quote tests place the opening quote at field start so
   the quote is unambiguously a quoted-field opener rather than a literal
   character inside an unquoted field.

No expected golden values were changed to make the native implementation
pass; the only pre-freeze corpus adjustment was the unsupported-mode input
format described in item 1.

## 7. Reproducing Phase 3

From the repository root:

```bash
# Full library runner: native tests, golden drift, Python smoke + differential
.venv/bin/python libraries/csv/tests/run_tests.py

# Golden drift only (must be exact CPython 3.12.3)
/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check

# Python test suite only
.venv/bin/python -m pytest -q libraries/csv/tests/python
```

Limitations: Pixi is unavailable, so no Pixi-based validation is claimed.
The harness measures compatibility only, not performance. The 1 GiB output
guard is verified through native checked-arithmetic tests rather than a real
1 GiB allocation.
