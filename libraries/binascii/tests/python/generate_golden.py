#!/usr/bin/env python3
"""Generate or drift-check the deterministic Phase 3 golden corpus.

Expected results come exclusively from the pinned CPython 3.12.3 oracle
(`oracle_cli.py`).  Run with the repository driver interpreter:

    .venv/bin/python libraries/binascii/tests/python/generate_golden.py --write
    .venv/bin/python libraries/binascii/tests/python/generate_golden.py --check
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase3_support import (  # noqa: E402
    GOLDEN_DIR,
    OP_NAMES,
    PHASE3_SCHEMA_VERSION,
    canonical_json,
    expected_from_oracle,
    request_for_case,
    run_oracle,
)
from smoke_support import (  # noqa: E402
    FLAG_BACKTICK,
    FLAG_HEADER,
    FLAG_ISTEXT,
    FLAG_NEWLINE,
    FLAG_QUOTETABS,
    FLAG_SEP_PRESENT,
    FLAG_STRICT,
)

ALL_BYTES = bytes(range(256))
CATEGORIES = ("uu", "base64", "quoted_printable", "hex", "checksum")


def _make(
    category: str,
    name: str,
    op: str,
    data: bytes,
    *,
    flags: int = 0,
    option1: int = 0,
    option2: int = 0,
) -> dict:
    assert op in OP_NAMES, op
    return {
        "id": f"{category}/{name}",
        "op": op,
        "flags": flags,
        "option1": option1,
        "option2": option2,
        "data_hex": data.hex(),
    }


def _qp_flags(quotetabs: bool, istext: bool, header: bool) -> int:
    return (
        (FLAG_QUOTETABS if quotetabs else 0)
        | (FLAG_ISTEXT if istext else 0)
        | (FLAG_HEADER if header else 0)
    )


def hex_cases() -> list[dict]:
    category = "hex"
    cases: list[dict] = []

    def add(name: str, op: str, data: bytes, **kw) -> None:
        cases.append(_make(category, name, op, data, **kw))

    basic = [
        ("empty", b""),
        ("nul", b"\x00"),
        ("ff", b"\xff"),
        ("abc", b"abc"),
        ("mixed", b"\x0f\x10\xf0\xff"),
        ("all_bytes", ALL_BYTES),
        ("zeros16", b"\x00" * 16),
        ("ffs16", b"\xff" * 16),
    ]
    for name, data in basic:
        add(f"b2a_hex_{name}", "b2a_hex", data, option1=1)

    for sep in (0, ord(":"), ord("-"), 0x5F, 0xFF):
        add(
            f"b2a_hex_sep_{sep}_len5_bps2",
            "b2a_hex",
            b"abcde",
            flags=FLAG_SEP_PRESENT,
            option1=2,
            option2=sep,
        )

    for length in range(0, 8):
        data = bytes(range(length))
        for bps in (1, 2, 3, 4, 5, 0, -1, -2, -3, -4, -5, 2**31 - 1, -(2**31)):
            add(
                f"b2a_hex_len{length}_bps{bps}",
                "b2a_hex",
                data,
                flags=FLAG_SEP_PRESENT,
                option1=bps,
                option2=ord(":"),
            )

    add(
        "b2a_hex_overflow_pos",
        "b2a_hex",
        b"abc",
        flags=FLAG_SEP_PRESENT,
        option1=2**31,
        option2=ord(":"),
    )
    add(
        "b2a_hex_overflow_neg",
        "b2a_hex",
        b"abc",
        flags=FLAG_SEP_PRESENT,
        option1=-(2**31) - 1,
        option2=ord(":"),
    )
    add("b2a_hex_overflow_no_sep", "b2a_hex", b"abc", option1=2**31)
    add("b2a_hex_no_sep_bps2", "b2a_hex", b"abc", option1=2)
    add("hexlify_sep", "hexlify", b"abcdef", flags=FLAG_SEP_PRESENT, option1=2, option2=ord(":"))
    add("hexlify_nosep", "hexlify", b"abcdef", option1=1)
    add(
        "hexlify_overflow",
        "hexlify",
        b"abc",
        flags=FLAG_SEP_PRESENT,
        option1=2**31,
        option2=ord(":"),
    )

    decode_named = [
        ("empty", b""),
        ("00", b"00"),
        ("ff", b"ff"),
        ("FF", b"FF"),
        ("mixed", b"aAbBcC"),
        ("all_bytes_lower", ALL_BYTES.hex().encode()),
        ("all_bytes_upper", ALL_BYTES.hex().upper().encode()),
        ("0fF0", b"0fF0"),
        ("embedded_nul", b"61\x0062"),
    ]
    for name, text in decode_named:
        add(f"a2b_hex_{name}", "a2b_hex", text)

    odd = [
        ("one_digit", b"0"),
        ("three_digits", b"abc"),
        ("three_zeros", b"000"),
        ("odd_g", b"g"),
        ("odd_0g0", b"0g0"),
        ("odd_space", b" 1"),
        ("odd_trailing_space", b"00 "),
        ("odd_newline", b"0\n"),
    ]
    for name, text in odd:
        add(f"a2b_hex_odd_{name}", "a2b_hex", text)

    for byte in range(256):
        add(f"a2b_hex_single_{byte:02x}", "a2b_hex", bytes([byte]))

    invalid = [
        ("0g", b"0g"),
        ("g0", b"g0"),
        ("zz", b"zz"),
        ("space", b"00 11"),
        ("newline", b"00\n11"),
        ("tab", b"00\t11"),
        ("high_80", b"\x80"),
        ("high_ff", b"\xff\xff"),
        ("nul_byte", b"\x00\x00"),
        ("plus", b"+1"),
        ("minus", b"-1"),
        ("embedded_space", b"0 1"),
    ]
    for name, text in invalid:
        add(f"a2b_hex_invalid_{name}", "a2b_hex", text)

    for byte in range(256):
        add(f"a2b_hex_valid_{byte:02x}", "a2b_hex", f"{byte:02x}".encode())
    for byte in range(0, 256, 16):
        add(f"a2b_hex_upper_{byte:02x}", "a2b_hex", f"{byte:02X}".encode())

    add("unhexlify_valid", "unhexlify", b"616263")
    add("unhexlify_odd", "unhexlify", b"61626")
    add("unhexlify_invalid", "unhexlify", b"61zz")
    return cases


def base64_cases() -> list[dict]:
    category = "base64"
    cases: list[dict] = []

    def add(name: str, op: str, data: bytes, **kw) -> None:
        cases.append(_make(category, name, op, data, **kw))

    patterns = [
        ("empty", b""),
        ("nul", b"\x00"),
        ("ff", b"\xff"),
        ("abc", b"abc"),
        ("zeros16", b"\x00" * 16),
        ("ffs16", b"\xff" * 16),
        ("all_bytes", ALL_BYTES),
        ("text", b"hello world\n"),
    ]
    for name, data in patterns:
        for newline in (False, True):
            add(
                f"b2a_base64_{name}_nl{int(newline)}",
                "b2a_base64",
                data,
                flags=FLAG_NEWLINE if newline else 0,
            )
    for length in list(range(0, 11)) + [30, 31, 32, 33, 255, 256, 1000]:
        data = bytes((index * 37) % 256 for index in range(length))
        for newline in (False, True):
            add(
                f"b2a_base64_len{length}_nl{int(newline)}",
                "b2a_base64",
                data,
                flags=FLAG_NEWLINE if newline else 0,
            )

    decode_named = [
        b"",
        b"YQ==",
        b"YWI=",
        b"YWJj",
        b"Zm9v",
        b"Zm9v\n",
        b"Zm\n9v",
        b"Zm 9v",
        b"\x00Zm9v",
        b"Zm9v\x00",
        b"YQ",
        b"YQ=",
        b"YQ==",
        b"YQ===",
        b"YQ====",
        b"YQ==YQ==",
        b"YWJj=",
        b"YWJj==",
        b"YR==",
        b"YWJ=",
        b"Y=",
        b"=YQ==",
        b"=AAA",
        b"Y=Q=",
        b"YQ=A",
        b"A",
        b"AAAAA",
        b"AAAAAAA",
        b"AA",
        b"AAA",
        b"AAAA",
        b"AAAAAA",
        b"AAAA\nAA",
        b"\n\nYQ==\n",
        b"\xffYQ==",
        b"Y\xffQ==",
        b"YQ\xff==",
        b"YQ==\xff",
        b"==",
        b"=",
        b"====",
        b"\n",
        b" \t\r\n",
    ]
    for index, data in enumerate(decode_named):
        for strict in (False, True):
            add(
                f"a2b_base64_named_{index:02d}_strict{int(strict)}",
                "a2b_base64",
                data,
                flags=FLAG_STRICT if strict else 0,
            )

    for data_count in range(0, 9):
        for pads in range(0, 5):
            data = b"A" * data_count + b"=" * pads
            for strict in (False, True):
                add(
                    f"a2b_base64_pad_d{data_count}_p{pads}_strict{int(strict)}",
                    "a2b_base64",
                    data,
                    flags=FLAG_STRICT if strict else 0,
                )

    for byte in range(256):
        data = b"YQ" + bytes([byte]) + b"=="
        for strict in (False, True):
            add(
                f"a2b_base64_inject_{byte:02x}_strict{int(strict)}",
                "a2b_base64",
                data,
                flags=FLAG_STRICT if strict else 0,
            )

    inject_values = (0, 9, 10, 13, 32, 43, 47, 48, 57, 61, 65, 90, 97, 122, 127, 128, 255)
    for position in range(8):
        for value in inject_values:
            base = bytearray(b"YQ==Zm9v")
            base[position] = value
            for strict in (False, True):
                add(
                    f"a2b_base64_inject_pos{position}_{value:02x}_strict{int(strict)}",
                    "a2b_base64",
                    bytes(base),
                    flags=FLAG_STRICT if strict else 0,
                )

    alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    for index, char in enumerate(alphabet):
        data = b"Y" + bytes([char]) + b"=="
        for strict in (False, True):
            add(
                f"a2b_base64_padbits_{index:02d}_strict{int(strict)}",
                "a2b_base64",
                data,
                flags=FLAG_STRICT if strict else 0,
            )
    return cases


def uu_cases() -> list[dict]:
    category = "uu"
    cases: list[dict] = []

    def add(name: str, op: str, data: bytes, **kw) -> None:
        cases.append(_make(category, name, op, data, **kw))

    for length in range(0, 48):
        data = bytes((index * 7 + 3) % 256 for index in range(length))
        for backtick in (False, True):
            add(
                f"b2a_uu_len{length}_bt{int(backtick)}",
                "b2a_uu",
                data,
                flags=FLAG_BACKTICK if backtick else 0,
            )

    for index in range(0, 256, 45):
        chunk = ALL_BYTES[index : index + 45]
        for backtick in (False, True):
            add(
                f"b2a_uu_chunk{index}_bt{int(backtick)}",
                "b2a_uu",
                chunk,
                flags=FLAG_BACKTICK if backtick else 0,
            )

    for name, data in (
        ("empty", b""),
        ("space", b" "),
        ("nul", b"\x00"),
        ("abc", b"abc"),
        ("forty_five", b"abc " * 15),
        ("forty_six", b"x" * 46),
        ("hundred", b"x" * 100),
    ):
        add(f"b2a_uu_pattern_{name}", "b2a_uu", data)

    for byte in range(256):
        add(f"a2b_uu_first_char_{byte:02x}", "a2b_uu", bytes([byte]))

    named = [
        b"#86)C\n",
        b"#86)C",
        b"#86",
        b"#",
        b" ",
        b"`",
        b"!00",
        b"!00\n",
        b"#86\nC",
        b"#86)C\t",
        b"#86)C ",
        b"#86)C`",
        b"#86)C\x00",
        b"#\t",
        b"#\x00",
        b"#88)@",
        b"#86)D",
        b"#86)B",
        b"#0000",
        b"!0",
        b"!000",
        b"!00  ",
        b"#86)C\r\n",
    ]
    for index, data in enumerate(named):
        add(f"a2b_uu_named_{index:02d}", "a2b_uu", data)

    for byte in range(256):
        add(f"a2b_uu_data_char_{byte:02x}", "a2b_uu", b"#" + bytes([byte]) + b"000")

    for byte in range(256):
        add(f"a2b_uu_trailing_{byte:02x}", "a2b_uu", b"!00" + bytes([byte]))

    for name, data in (
        ("dot_first", b".0000"),
        ("zero_first", b"\x000000"),
        ("backtick_first", b"`0000"),
        ("high_first", b"\xff0000"),
    ):
        add(f"a2b_uu_unusual_len_{name}", "a2b_uu", data)
    return cases


def quoted_printable_cases() -> list[dict]:
    category = "quoted_printable"
    cases: list[dict] = []

    def add(name: str, op: str, data: bytes, **kw) -> None:
        cases.append(_make(category, name, op, data, **kw))

    for byte in range(256):
        for quotetabs in (False, True):
            for istext in (False, True):
                for header in (False, True):
                    name = (
                        f"b2a_qp_byte{byte:02x}_qt{int(quotetabs)}_it{int(istext)}_hd{int(header)}"
                    )
                    add(
                        name,
                        "b2a_qp",
                        bytes([byte]),
                        flags=_qp_flags(quotetabs, istext, header),
                    )

    named = [
        b"",
        b"abc def",
        b"abc ",
        b"abc \n",
        b"abc \t\n",
        b"abc\t",
        b"abc\n",
        b"abc\r\n",
        b"abc\r",
        b"abc\r\nxyz",
        b"abc\nxyz",
        b"abc \r\nxyz",
        b"abc=def",
        b"=",
        b"==",
        b".",
        b".\n",
        b".\x00",
        b".\r",
        b".X",
        b"a.b",
        b"..\n",
        b".\n.",
        b"\n.",
        b"a\n.b",
        b"_",
        b"a_b",
        b"a b",
        b" a",
        b"a ",
        b"a  \n",
        b"a\t\n",
        b"a" * 75,
        b"a" * 76,
        b"a" * 77,
        b"a" * 78,
        b"a" * 150,
        b"\xff" * 40,
        b"\x00\x01\x7f\x80\xff",
        b"a" * 70 + b"\xff" * 5,
        b"a" * 73 + b"\xff",
        b"a" * 72 + b"\xff" * 2,
        b"a" * 70 + b" = " + b"b",
        b"line1\nline2\r\nline3\rline4",
        b"first\nsecond\r\n",
        b"first\r\nsecond\n",
    ]
    for index, data in enumerate(named):
        for quotetabs in (False, True):
            for istext in (False, True):
                for header in (False, True):
                    name = (
                        f"b2a_qp_named_{index:02d}"
                        f"_qt{int(quotetabs)}_it{int(istext)}_hd{int(header)}"
                    )
                    add(
                        name,
                        "b2a_qp",
                        data,
                        flags=_qp_flags(quotetabs, istext, header),
                    )

    for byte in range(256):
        for istext in (False, True):
            add(
                f"b2a_qp_dot_next_{byte:02x}_it{int(istext)}",
                "b2a_qp",
                b"." + bytes([byte]),
                flags=_qp_flags(False, istext, False),
            )

    for byte in range(256):
        for header in (False, True):
            add(
                f"a2b_qp_byte{byte:02x}_hd{int(header)}",
                "a2b_qp",
                bytes([byte]),
                flags=FLAG_HEADER if header else 0,
            )

    decode_named = [
        b"",
        b"abc",
        b"a=62c",
        b"=41",
        b"=4a",
        b"=4A",
        b"=00",
        b"=FF",
        b"=ff",
        b"=4G",
        b"=G4",
        b"=G=41",
        b"=4=41",
        b"==41",
        b"===",
        b"====",
        b"=",
        b"=4",
        b"=G",
        b"= ",
        b"= 41",
        b"a=",
        b"a= ",
        b"a=\n",
        b"a=\r",
        b"a=\r\n",
        b"a=\rX",
        b"a=\rX\nY",
        b"a=\r\r\nb",
        b"= \n",
        b"abc=\nxyz",
        b"abc=\r\nxyz",
        b"abc=\rxyz",
        b"=\n",
        b"=\r",
        b"=\r\n",
        b"a_b",
        b"_",
        b"__",
        b"=5F",
        b"=5f",
        b"a=5Fb",
        b"a_b=5Fc",
        b"a_b=5fc",
        b"\x00",
        b"\x80\xff",
        b"a\x00b",
        b"a\n_b",
        b"=\n=",
        b"=4=5A",
        b"=41=42",
        b"=4=41\n",
    ]
    for index, data in enumerate(decode_named):
        for header in (False, True):
            add(
                f"a2b_qp_named_{index:02d}_hd{int(header)}",
                "a2b_qp",
                data,
                flags=FLAG_HEADER if header else 0,
            )

    for count in range(0, 11):
        for header in (False, True):
            add(
                f"a2b_qp_equals_run_{count}_hd{int(header)}",
                "a2b_qp",
                b"=" * count,
                flags=FLAG_HEADER if header else 0,
            )
    return cases


def checksum_cases() -> list[dict]:
    category = "checksum"
    cases: list[dict] = []

    def add(name: str, op: str, data: bytes, initial: int) -> None:
        cases.append(_make(category, name, op, data, option1=initial))

    patterns = [
        ("empty", b""),
        ("a", b"a"),
        ("abc", b"abc"),
        ("123456789", b"123456789"),
        ("all_bytes", ALL_BYTES),
        ("hello", b"hello world"),
        ("zeros64", b"\x00" * 64),
        ("ffs64", b"\xff" * 64),
        ("all_bytes_x4", ALL_BYTES * 4),
    ]
    crc32_initial = (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF)
    for name, data in patterns:
        for initial in crc32_initial:
            add(f"crc32_{name}_init{initial:08x}", "crc32", data, initial)
    for byte in range(256):
        add(f"crc32_byte_{byte:02x}", "crc32", bytes([byte]), 0)

    crc_hqx_initial = (0, 1, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF)
    for name, data in patterns:
        for initial in crc_hqx_initial:
            add(f"crc_hqx_{name}_init{initial:04x}", "crc_hqx", data, initial)
    for byte in range(256):
        add(f"crc_hqx_byte_{byte:02x}", "crc_hqx", bytes([byte]), 0)
    return cases


BUILDERS: dict[str, Callable[[], list[dict]]] = {
    "uu": uu_cases,
    "base64": base64_cases,
    "quoted_printable": quoted_printable_cases,
    "hex": hex_cases,
    "checksum": checksum_cases,
}


def render_category(category: str) -> tuple[dict, str]:
    raw_cases = BUILDERS[category]()
    seen: set[str] = set()
    for case in raw_cases:
        if case["id"] in seen:
            raise AssertionError(f"duplicate case id: {case['id']}")
        seen.add(case["id"])
    raw_cases.sort(key=lambda case: case["id"])
    requests = [request_for_case(case) for case in raw_cases]
    responses = run_oracle(requests)
    if len(responses) != len(raw_cases):
        raise AssertionError("oracle response count mismatch")
    cases = []
    for case, response in zip(raw_cases, responses, strict=True):
        expected = expected_from_oracle(case, response)
        cases.append({**case, "expected": expected})
    document = {
        "schema_version": PHASE3_SCHEMA_VERSION,
        "category": category,
        "oracle": {
            "implementation": "cpython",
            "version": "3.12.3",
        },
        "case_count": len(cases),
        "cases": cases,
    }
    return document, canonical_json(document)


def write_all() -> int:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    for category in CATEGORIES:
        document, text = render_category(category)
        path = GOLDEN_DIR / f"{category}.json"
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.relative_to(GOLDEN_DIR.parents[4])}: {document['case_count']} cases")
    return 0


def check_all() -> int:
    if not GOLDEN_DIR.is_dir():
        print(f"golden directory missing: {GOLDEN_DIR}", file=sys.stderr)
        return 1
    failures = 0
    expected_files = {f"{category}.json" for category in CATEGORIES}
    actual_files = {path.name for path in GOLDEN_DIR.glob("*.json")}
    if actual_files != expected_files:
        print(
            f"golden file set drift: expected {sorted(expected_files)} "
            f"found {sorted(actual_files)}",
            file=sys.stderr,
        )
        failures += 1
    for category in CATEGORIES:
        path = GOLDEN_DIR / f"{category}.json"
        if not path.is_file():
            print(f"missing golden file: {path}", file=sys.stderr)
            failures += 1
            continue
        _, regenerated = render_category(category)
        stored = path.read_text(encoding="utf-8")
        if stored != regenerated:
            print(f"golden drift detected in {path}", file=sys.stderr)
            failures += 1
    if failures == 0:
        print("golden corpus matches CPython 3.12.3 oracle (no drift)")
        return 0
    return 1


def main(argv: list[str]) -> int:
    if argv == ["--write"]:
        return write_all()
    if argv == ["--check"]:
        return check_all()
    print("usage: generate_golden.py --write | --check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
