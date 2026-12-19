"""Deterministic golden-vector generator for PyroMojo CSV Phase 3.

Run only with the exact CPython 3.12.3 oracle at /usr/bin/python3.12:

    /usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py
    /usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py --check

The generator records CPython 3.12.3 observations only; it never imports or
executes the native Mojo implementation. `--check` regenerates the corpus in
memory and compares the bytes with the committed golden file without writing.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
PYTHON_TESTS = HERE.parents[1] / "python"
if str(PYTHON_TESTS) not in sys.path:
    sys.path.insert(0, str(PYTHON_TESTS))

from csv_oracle import (  # noqa: E402
    DIALECT_FIELDS,
    ORACLE_VERSION_TEXT,
    execute,
    require_oracle,
)
from csv_smoke_support import DialectSpec  # noqa: E402

GOLDEN_PATH = HERE.with_name("golden_cases.json")
FORMAT = "pyromojo-csv-golden-v1"
GENERATED_PARSE_SEED = 0x5EED1001
GENERATED_WRITE_SEED = 0x5EED1002
GENERATED_PARSE_COUNT = 100
GENERATED_WRITE_COUNT = 60


def _dialect_dict(dialect: DialectSpec) -> dict[str, Any]:
    return {key: getattr(dialect, key) for key in DIALECT_FIELDS}


class CorpusBuilder:
    def __init__(self) -> None:
        self.cases: list[dict[str, Any]] = []
        self.ids: set[str] = set()
        self.counters: dict[str, int] = {}

    def add(
        self,
        prefix: str,
        op: str,
        dialect: DialectSpec | None = None,
        *,
        scope: str = "supported",
        **request: Any,
    ) -> None:
        index = self.counters.get(prefix, 0) + 1
        self.counters[prefix] = index
        case_id = f"{prefix}-{index:03d}"
        if case_id in self.ids:
            raise AssertionError(f"duplicate golden case id: {case_id}")
        self.ids.add(case_id)
        full_request: dict[str, Any] = {"op": op, **request}
        if dialect is not None:
            full_request["dialect"] = _dialect_dict(dialect)
        result = execute(full_request)
        entry: dict[str, Any] = {
            "id": case_id,
            "op": op,
            "scope": scope,
        }
        if dialect is not None:
            entry["dialect"] = _dialect_dict(dialect)
        entry["request"] = request
        entry["oracle"] = result
        self.cases.append(entry)

    def parse(
        self,
        prefix: str,
        text: str,
        dialect: DialectSpec | None = None,
        *,
        scope: str = "supported",
    ) -> None:
        self.add(prefix, "parse", dialect or DialectSpec(), scope=scope, text=text)

    def write(
        self,
        prefix: str,
        rows: list[list[str]],
        dialect: DialectSpec | None = None,
        *,
        scope: str = "supported",
    ) -> None:
        self.add(prefix, "write", dialect or DialectSpec(), scope=scope, rows=rows)

    def query(self, prefix: str, op: str, **request: Any) -> None:
        if op == "get_dialect":
            self.add(prefix, op, name=request["name"])
        else:
            self.add(prefix, op)


def _escape_dialect(**overrides: Any) -> DialectSpec:
    return DialectSpec(has_escapechar=True, escapechar="\\", **overrides)


def build_cases() -> list[dict[str, Any]]:
    corpus = CorpusBuilder()

    # --- Dialect queries ---
    for name in ("excel", "excel-tab", "unix", "missing", "", "Excel", " excel", "α"):
        corpus.query("dialect-get", "get_dialect", name=name)
    corpus.query("dialect-list", "list_dialects")

    # --- Parser: basic rows, empty fields, line endings ---
    basic_texts = [
        "",
        "\n",
        "\r",
        "\r\n",
        "\n\n",
        "\r\r",
        "\r\n\r\n",
        "\n\r",
        "a",
        "a\n",
        "a\r",
        "a\r\n",
        ",",
        ",\n",
        ",,",
        ",,\n",
        "a,",
        "a,\n",
        ",a\n",
        "a,b",
        "a,b\nc,d\n",
        "a,b\r\nc,d\r\n",
        "a,b\rc,d\r",
        "a\r\rb",
        "a\n\rb",
        "a\r\nb",
        "a\nb\r\nc\r d\r\n",
        "a,b\n\nc",
        "\r\n\r\na",
        "α,β\n😀,x\n",
        "e\u0301,x\n",
        "\x00,\x01\n",
        "a\x00b,c\n",
    ]
    for text in basic_texts:
        corpus.parse("parse-basic", text)
        corpus.parse("parse-basic-strict", text, DialectSpec(strict=True))

    # --- Parser: quotes and after-quote behavior ---
    quote_texts = [
        '"a"',
        '"a"\n',
        '""',
        '""\n',
        '""\r\n',
        '"a,b"',
        '"a""b"',
        '"a""b"\n',
        '"a\nb"',
        '"a\r\nb"',
        '"a\rb"',
        '"a"x\n',
        '"a" x\n',
        '"a",b',
        '"a" ,b',
        '"a"b,c\n',
        'a"b,c\n',
        'a"b"c,d\n',
        '"a',
        '"a\n',
        '"a\r\n',
        '"a""',
        '"a"""',
        '""""',
        'a,b"c,d\n',
        '"a"\n"b"\n',
        '"a\nb",c\r\nd,e\n',
        '"a"\r\n',
        '"a"\r',
        '"a",\r\n',
        '"a",\r',
        "a,b\r\n\r\nc\r\n",
        ' "a", b\n',
        '"a"b,c\n',
    ]
    for text in quote_texts:
        corpus.parse("parse-quote", text)
        corpus.parse("parse-quote-strict", text, DialectSpec(strict=True))

    # --- Parser: doublequote=False with/without escapechar and strict ---
    dqfalse_texts = [
        '"a""b"',
        '"a"x',
        '"a"c',
        '"a" ',
        '"a""',
        '""""',
        '"a""b"x',
        '"a" ,b',
        '"a",b',
        '"a"\n',
        '"a""b"\n',
    ]
    for text in dqfalse_texts:
        corpus.parse("parse-dqfalse", text, DialectSpec(doublequote=False))
        corpus.parse("parse-dqfalse-strict", text, DialectSpec(doublequote=False, strict=True))
        corpus.parse("parse-dqfalse-esc", text, _escape_dialect(doublequote=False))
        corpus.parse(
            "parse-dqfalse-strict-esc",
            text,
            _escape_dialect(doublequote=False, strict=True),
        )

    # --- Parser: escape characters, EOF quirks, escaped newlines ---
    escape_texts = [
        "a\\,b",
        "a\\\\b",
        'a\\"b',
        "a\\\nb",
        "a\\\r\nb",
        "a\\\rb",
        "a\\",
        "a\\\n",
        '"a\\"b"',
        '"a\\\\"',
        '"a\\\nb"',
        '"a\\\r\nb"',
        '"a\\\rb"',
        '"a\\',
        "a\\,",
        "a\\\r\n",
        "a\\\n\n",
        "a\\\n\r",
        "a\\\n\r\n",
        "a\\\n,b",
        'a\\\n"b"',
        "a\\\n\\",
        "\\,a",
        "\\a, b",
        '"\\a"',
    ]
    for text in escape_texts:
        corpus.parse("parse-escape", text, _escape_dialect())
        corpus.parse("parse-escape-strict", text, _escape_dialect(strict=True))

    # --- Parser: skipinitialspace ---
    skip_texts = [
        " a,b\n",
        "   a, b\n",
        " a , b\n",
        "\ta, b\n",
        " a",
        " ",
        " ,",
        '  "a b" , c\n',
        "a, b\n",
        " a\\,b\n",
    ]
    for text in skip_texts:
        corpus.parse("parse-skip", text, DialectSpec(skipinitialspace=True))
        corpus.parse(
            "parse-skip-strict",
            text,
            DialectSpec(skipinitialspace=True, strict=True),
        )

    # --- Parser: QUOTE_NONE and no-quotechar configurations ---
    qnone_texts = ["a,b\n", '"a",b\n', ' "a",b\n', "a\\,b", ' "a"x,b']
    for text in qnone_texts:
        corpus.parse("parse-qnone", text, DialectSpec(quoting=3))
        corpus.parse("parse-qnone-strict", text, DialectSpec(quoting=3, strict=True))
        corpus.parse("parse-qnone-esc", text, _escape_dialect(quoting=3))
        corpus.parse(
            "parse-noquote-qnone-esc",
            text,
            _escape_dialect(quoting=3, has_quotechar=False),
        )
    for text in ['"a",b\n', '"a\nb",c\n', "a,b\n"]:
        corpus.parse(
            "parse-noquote-qnone",
            text,
            DialectSpec(quoting=3, has_quotechar=False),
        )

    # --- Parser: reader ignores dialect lineterminator ---
    for text in ["a\n", "a\r\nb\r\n", '"a", b']:
        for terminator in ("|", "", "XYZ"):
            corpus.parse(
                "parse-lt-ignored",
                text,
                DialectSpec(lineterminator=terminator),
            )

    # --- Parser: Unicode and multi-byte controls ---
    corpus.parse("parse-unicode", "a😀b\n", DialectSpec(delimiter="😀"))
    corpus.parse(
        "parse-unicode",
        "«a😀b»c\n",
        DialectSpec(delimiter="😀", quotechar="«"),
    )
    corpus.parse("parse-unicode", "😀a😀😀b😀,c\n", DialectSpec(quotechar="😀"))
    corpus.parse(
        "parse-unicode",
        "a😀,b\n",
        DialectSpec(has_escapechar=True, escapechar="😀"),
    )
    corpus.parse("parse-unicode", "e\u0301a", DialectSpec(quotechar="\u0301"))
    corpus.parse(
        "parse-same-controls",
        'a"b\n',
        DialectSpec(delimiter='"', quotechar='"'),
    )
    corpus.parse(
        "parse-same-controls",
        '"a"b\n',
        DialectSpec(quotechar='"', has_escapechar=True, escapechar='"'),
    )
    corpus.parse(
        "parse-same-controls",
        "a\\b,c\n",
        DialectSpec(delimiter="\\", has_escapechar=True, escapechar="\\"),
    )

    # --- Parser: code-point field-size limits ---
    limit_texts = [
        "",
        "\n",
        "a\n",
        "ab\n",
        "abc\n",
        ",,\n",
        '"😀"\n',
        '"😀a"\n',
        "😀\n",
        "😀a\n",
    ]
    for limit in (0, 1, 2, 3):
        for text in limit_texts:
            corpus.parse(
                "parse-limit",
                text,
                DialectSpec(field_size_limit=limit),
            )
    for limit in (1024, -5):
        corpus.parse(
            "parse-limit-boundary",
            "a" * 1024 + "\n",
            DialectSpec(field_size_limit=limit),
        )
        corpus.parse(
            "parse-limit-boundary",
            "a" * 1025 + "\n",
            DialectSpec(field_size_limit=limit),
        )
    corpus.parse(
        "parse-limit-boundary",
        "😀" * 1024 + "\n",
        DialectSpec(field_size_limit=1024),
    )

    # --- Invalid dialect configurations (parse and write) ---
    invalid_dialects = [
        {"delimiter": ""},
        {"delimiter": "ab"},
        {"delimiter": ";;"},
        {"quotechar": ""},
        {"quotechar": "ab"},
        {"has_escapechar": True, "escapechar": ""},
        {"has_escapechar": True, "escapechar": "ab"},
        {"quoting": -1},
        {"quoting": 6},
        {"quoting": 99},
        {"has_quotechar": False, "quoting": 0},
        {"has_quotechar": False, "quoting": 1},
        {"has_quotechar": False, "quoting": 2},
    ]
    for overrides in invalid_dialects:
        dialect = DialectSpec(**overrides)
        corpus.parse("parse-invalid-dialect", "a\n", dialect)
        corpus.write("write-invalid-dialect", [["a"]], dialect)

    # --- Unsupported quoting modes: documented native value: rejection ---
    for mode in (2, 4, 5):
        corpus.parse(
            "parse-unsupported-mode",
            '"1","2"\n',
            DialectSpec(quoting=mode),
            scope="unsupported_quoting",
        )
        corpus.parse(
            "parse-unsupported-mode",
            '"a",b\n',
            _escape_dialect(quoting=mode),
            scope="unsupported_quoting",
        )
        corpus.write(
            "write-unsupported-mode",
            [["a", "1"]],
            DialectSpec(quoting=mode),
            scope="unsupported_quoting",
        )
        corpus.write(
            "write-unsupported-mode",
            [["a,b"]],
            _escape_dialect(quoting=mode),
            scope="unsupported_quoting",
        )

    # --- Writer: base rows across quoting/option combinations ---
    base_rows = [
        [],
        [[]],
        [[""]],
        [["", ""]],
        [["a"]],
        [["a", "b"]],
        [["a", "b"], ["c", "d"]],
        [["a,b"]],
        [['a"b']],
        [["a\nb"]],
        [["a\rb"]],
        [["a\r\nb"]],
        [["a", "b", ""]],
        [["a\\b"]],
        [["\x00", "😀"]],
        [["α", "β"], ["😀", "x"]],
        [["e\u0301", ""]],
        [["a|b"]],
        [["aXb"]],
        [["aXYb"]],
        [[" "]],
        [["  "]],
        [["", "a"]],
        [["a", ""]],
    ]
    writer_variants: list[tuple[str, DialectSpec]] = [
        ("minimal", DialectSpec()),
        ("all", DialectSpec(quoting=1)),
        ("none-esc", _escape_dialect(quoting=3)),
        ("dqfalse-esc", _escape_dialect(doublequote=False)),
        ("none-noquote-esc", _escape_dialect(quoting=3, has_quotechar=False)),
        ("lt-lf", DialectSpec(lineterminator="\n")),
        ("lt-empty", DialectSpec(lineterminator="")),
        ("lt-multi", DialectSpec(lineterminator="XYZ")),
        ("space-skip", DialectSpec(delimiter=" ", skipinitialspace=True)),
        ("all-dqfalse-esc", _escape_dialect(quoting=1, doublequote=False)),
    ]
    for rows in base_rows:
        for label, dialect in writer_variants:
            corpus.write(f"write-{label}", rows, dialect)

    # --- Writer: space delimiter + skipinitialspace empty-field rules ---
    space_rows = [
        [[""]],
        [["", ""]],
        [["a", ""]],
        [[" "]],
        [["  "]],
        [["", "a"]],
        [[" ", " "]],
    ]
    for rows in space_rows:
        corpus.write(
            "write-space",
            rows,
            DialectSpec(delimiter=" ", skipinitialspace=True, quoting=1),
        )
        corpus.write(
            "write-space",
            rows,
            _escape_dialect(delimiter=" ", skipinitialspace=True, quoting=3),
        )
        corpus.write(
            "write-space",
            rows,
            DialectSpec(delimiter=" ", skipinitialspace=True, quoting=3),
        )
        corpus.write(
            "write-space",
            rows,
            DialectSpec(delimiter=" ", skipinitialspace=True),
        )

    # --- Writer: lineterminator characters are special in fields ---
    lt_rows = [
        [["X"]],
        [["Y"]],
        [["Z"]],
        [["aXb"]],
        [["a,b"]],
        [['a"b']],
        [["a\\b"]],
    ]
    for rows in lt_rows:
        corpus.write("write-lt-char", rows, DialectSpec(lineterminator="XYZ"))
        corpus.write(
            "write-lt-char",
            rows,
            _escape_dialect(lineterminator="XYZ", quoting=3),
        )
        corpus.write("write-lt-char", rows, DialectSpec(lineterminator="XYZ", quoting=1))

    # --- Writer: QUOTE_NONE escaping and errors ---
    none_rows = [
        [["a,b"]],
        [['a"b']],
        [["a\\b"]],
        [["a\nb"]],
        [["a"]],
        [[""]],
        [["", ""]],
        [["a,b", "c"]],
        [['a"b', "c"]],
    ]
    for rows in none_rows:
        corpus.write("write-qnone", rows, DialectSpec(quoting=3))
        corpus.write("write-qnone", rows, _escape_dialect(quoting=3))
        corpus.write(
            "write-qnone",
            rows,
            _escape_dialect(quoting=3, has_quotechar=False),
        )
        corpus.write(
            "write-qnone",
            rows,
            DialectSpec(quoting=3, has_quotechar=False),
        )

    # --- Writer: same controls, Unicode, astral, combining ---
    corpus.write(
        "write-controls",
        [['a"b', '"']],
        DialectSpec(delimiter='"', quotechar='"'),
    )
    corpus.write("write-controls", [['a"b']], _escape_dialect(quotechar='"'))
    corpus.write(
        "write-controls",
        [["a\\b"]],
        DialectSpec(delimiter="\\", has_escapechar=True, escapechar="\\"),
    )
    corpus.write("write-controls", [["a😀b"]], DialectSpec(delimiter="😀"))
    corpus.write("write-controls", [["a«b", "«"]], DialectSpec(quotechar="«"))
    corpus.write(
        "write-controls",
        [["a😀b", "«c»"]],
        DialectSpec(delimiter="😀", quotechar="«", quoting=1),
    )
    corpus.write(
        "write-controls",
        [["a😀b"]],
        DialectSpec(has_escapechar=True, escapechar="😀"),
    )
    corpus.write("write-controls", [["a😀b"]], _escape_dialect(quoting=3))
    corpus.write(
        "write-controls",
        [["e\u0301", "😀"]],
        DialectSpec(quotechar="\u0301", quoting=1),
    )

    # --- Deterministic generated golden cases ---
    pick_chars = [
        ",",
        ";",
        "|",
        "\t",
        " ",
        ":",
        '"',
        "'",
        "\\",
        "\n",
        "\r",
        "a",
        "b",
        "0",
        "\x00",
        "\u00e9",
        "\U0001f600",
        "\u0301",
    ]
    delimiters = [
        ",",
        ";",
        "|",
        "\t",
        " ",
        ":",
        "\u00e9",
        "\U0001f600",
        "\\",
        '"',
        "\x00",
    ]
    quotes = ['"', "'", "|", "\U0001f600", "\\", "\x00", ";", ","]
    escapes = ["\\", "|", "!", "\U0001f600", '"', ",", "\x00"]
    terminators = ["\r\n", "\n", "\r", "|", "", "XYZ", "\U0001f600", ","]

    def generated_dialect(rng: random.Random) -> DialectSpec:
        delimiter = rng.choice(delimiters)
        has_quotechar = rng.random() < 0.85
        quotechar = rng.choice(quotes + [delimiter]) if has_quotechar else ""
        has_escapechar = rng.random() < 0.5
        escapechar = rng.choice(escapes + [delimiter, quotechar]) if has_escapechar else ""
        quoting = rng.choice([0, 1, 3])
        if not has_quotechar and rng.random() < 0.85:
            quoting = 3
        return DialectSpec(
            delimiter=delimiter,
            quotechar=quotechar,
            has_quotechar=has_quotechar,
            escapechar=escapechar,
            has_escapechar=has_escapechar,
            doublequote=rng.random() < 0.75,
            skipinitialspace=rng.random() < 0.35,
            lineterminator=rng.choice(terminators),
            quoting=quoting,
            strict=rng.random() < 0.4,
            field_size_limit=rng.choice([0, 1, 2, 3, 5, 10, 131072]),
        )

    parse_rng = random.Random(GENERATED_PARSE_SEED)
    for _ in range(GENERATED_PARSE_COUNT):
        dialect = generated_dialect(parse_rng)
        alphabet = list(pick_chars)
        for value in (
            dialect.delimiter,
            dialect.quotechar,
            dialect.escapechar,
            dialect.lineterminator,
        ):
            if value:
                alphabet.extend(list(value))
        alphabet = list(dict.fromkeys(alphabet))
        text = "".join(parse_rng.choice(alphabet) for _ in range(parse_rng.randint(0, 36)))
        corpus.parse("generated-parse", text, dialect)

    write_rng = random.Random(GENERATED_WRITE_SEED)
    for _ in range(GENERATED_WRITE_COUNT):
        dialect = generated_dialect(write_rng)
        alphabet = list(pick_chars)
        for value in (
            dialect.delimiter,
            dialect.quotechar,
            dialect.escapechar,
            dialect.lineterminator,
        ):
            if value:
                alphabet.extend(list(value))
        alphabet = list(dict.fromkeys(alphabet))
        rows = [
            [
                "".join(write_rng.choice(alphabet) for _ in range(write_rng.randint(0, 8)))
                for _ in range(write_rng.randint(0, 4))
            ]
            for _ in range(write_rng.randint(0, 4))
        ]
        corpus.write("generated-write", rows, dialect)

    return corpus.cases


def render_corpus() -> str:
    cases = build_cases()
    document = {
        "format": FORMAT,
        "oracle": {"implementation": "CPython", "version": ORACLE_VERSION_TEXT},
        "generated": {
            "parse_seed": GENERATED_PARSE_SEED,
            "parse_count": GENERATED_PARSE_COUNT,
            "write_seed": GENERATED_WRITE_SEED,
            "write_count": GENERATED_WRITE_COUNT,
        },
        "case_count": len(cases),
        "cases": cases,
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    require_oracle()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate in memory and compare against golden_cases.json",
    )
    args = parser.parse_args(argv)
    rendered = render_corpus()
    if args.check:
        if not GOLDEN_PATH.is_file():
            raise SystemExit(f"golden corpus missing: {GOLDEN_PATH}")
        existing = GOLDEN_PATH.read_text(encoding="utf-8")
        if existing != rendered:
            raise SystemExit(
                "golden corpus drift detected: regenerate with "
                "/usr/bin/python3.12 libraries/csv/tests/vectors/generate_vectors.py "
                "only after reviewing the behavior change"
            )
        case_count = json.loads(rendered)["case_count"]
        print(f"{case_count} cases, drift check clean")
        return 0
    GOLDEN_PATH.write_text(rendered, encoding="utf-8")
    case_count = json.loads(rendered)["case_count"]
    print(f"wrote {case_count} golden cases to {GOLDEN_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
