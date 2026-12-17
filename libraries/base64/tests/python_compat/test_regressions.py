"""Permanent regression tests for defects found during Stage 3."""

from __future__ import annotations

import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.campaign import assert_campaign_ok, run_campaign  # noqa: E402
from support.mojo_runner import run_native  # noqa: E402
from support.serialization import Case, native_category  # noqa: E402


def test_base32_map01_translation_before_padding_strip(base64_cli: Path) -> None:
    cases = [
        Case(
            "b32decode",
            data=b"ME=====1",
            map01=b"=",
            label="regression_map01_eq_trailing",
            category="regression",
        ),
        Case(
            "b32decode",
            data=b"abcdefg1",
            map01=b"=",
            casefold=True,
            label="regression_map01_eq_casefold",
            category="regression",
        ),
        Case(
            "b32decode",
            data=b"11111111",
            map01=b"=",
            label="regression_map01_eq_invalid",
            category="regression",
        ),
    ]
    result = run_campaign(base64_cli, cases)
    assert_campaign_ok(result, expected_total=len(cases))

    native = run_native(base64_cli, cases)
    assert native[0]["ok"] and native[0]["value"] == b"a"
    assert native[1]["ok"] and native[1]["value"] == bytes.fromhex("00443214")
    assert not native[2]["ok"]
    assert native_category(native[2]["error_message"]) == "padding"


def test_base32_all_single_byte_map01_values(base64_cli: Path) -> None:
    cases: list[Case] = []
    payloads = [b"ME=====1", b"abcdefg1", b"11111111", b"0======="]
    for map01_value in range(256):
        map01 = bytes([map01_value])
        for payload_index, data in enumerate(payloads):
            for casefold in (False, True):
                cases.append(
                    Case(
                        op="b32decode",
                        data=data,
                        map01=map01,
                        casefold=casefold,
                        label=f"map01_byte_{map01_value:02x}_{payload_index}_{casefold}",
                        category="regression",
                        seed=20261295,
                        index=len(cases),
                    )
                )
    result = run_campaign(base64_cli, cases, chunk_size=500)
    assert_campaign_ok(result, expected_total=len(cases))
