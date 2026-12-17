"""Native error category and permissive/strict contract checks."""

from __future__ import annotations

import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.mojo_runner import run_native  # noqa: E402
from support.serialization import Case, native_category  # noqa: E402


def _expect_error(binary: Path, case: Case, category: str) -> str:
    result = run_native(binary, [case])[0]
    assert not result["ok"], f"expected error, got success\n{case.describe()}"
    message = result["error_message"]
    assert native_category(message) == category, (
        f"expected {category!r}, got {message!r}\n{case.describe()}"
    )
    return message


def test_error_categories_are_deterministic(base64_cli: Path) -> None:
    checks = [
        (Case("b16decode", data=b"01G", label="b16_alpha"), "alphabet"),
        (Case("b16decode", data=b"010", label="b16_len"), "length"),
        (Case("b32decode", data=b"ME", label="b32_pad"), "padding"),
        (Case("b32decode", data=b"me======", label="b32_alpha"), "alphabet"),
        (
            Case("b32decode", data=b"M1023456", map01=b"LL", label="b32_map01"),
            "value",
        ),
        (
            Case("b32decode", data=b"abc", map01=b"LL", label="b32_order"),
            "padding",
        ),
        (
            Case("b64encode", data=b"ab", altchars=b"*", label="b64_alt_len"),
            "value",
        ),
        (Case("b64decode", data=b"YQ", label="b64_pad"), "padding"),
        (
            Case("b64decode", data=b"YWJjZ", label="b64_len"),
            "length",
        ),
        (
            Case("b64decode", data=b"YWJj\n", validate=True, label="b64_strict_alpha"),
            "alphabet",
        ),
        (Case("b85decode", data=b"0000\x00", label="b85_alpha"), "alphabet"),
        (Case("b85decode", data=b"|NsC1", label="b85_overflow"), "overflow"),
        (Case("a85decode", data=b"abcx", label="a85_alpha"), "alphabet"),
        (Case("a85decode", data=b"a z bc", label="a85_z"), "alphabet"),
        (Case("a85decode", data=b"s", label="a85_overflow"), "overflow"),
        (
            Case("a85decode", data=b"rr", adobe=True, label="a85_adobe"),
            "padding",
        ),
    ]
    failures: list[str] = []
    for case, category in checks:
        try:
            _expect_error(base64_cli, case, category)
        except AssertionError as exc:
            failures.append(str(exc))
    if failures:
        raise AssertionError(
            f"{len(failures)} error contract failure(s):\n" + "\n\n".join(failures)
        )


def test_observed_permissive_and_strict_quirks_native(base64_cli: Path) -> None:
    cases = [
        Case("b64decode", data=b"YW]3=", label="permissive_discard"),
        Case("b64decode", data=b"=YQ==", label="permissive_leading"),
        Case("b64decode", data=b"YWJj====", validate=True, label="strict_full_padding"),
        Case("b64decode", data=b"YQ==\nYQ==", label="permissive_stop_after_pad"),
        Case("b64decode", data=b"YQ===", validate=True, label="strict_excess_pad"),
        Case("b64decode", data=b"=YQ==", validate=True, label="strict_leading_pad"),
    ]
    results = run_native(base64_cli, cases)
    # Expected success/failure shape; exact bytes are checked by golden/differential tests.
    assert results[0]["ok"] and results[0]["value"] == b"am"
    assert results[1]["ok"] and results[1]["value"] == b"a"
    assert results[2]["ok"] and results[2]["value"] == b"abc"
    assert results[3]["ok"] and results[3]["value"] == b"a"
    assert not results[4]["ok"]
    assert native_category(results[4]["error_message"]) == "padding"
    assert not results[5]["ok"]
    assert native_category(results[5]["error_message"]) == "padding"

    wrapper_cases = [
        Case("standard_b64decode", data=b"YWJj\n", validate=True, label="wrapper_std_strict"),
        Case("standard_b64decode", data=b"YWJj\n", validate=False, label="wrapper_std_perm"),
        Case("urlsafe_b64decode", data=b"YWJj\n", validate=True, label="wrapper_url_strict"),
        Case("urlsafe_b64decode", data=b"-_8=", validate=True, label="wrapper_url_ok"),
        Case("urlsafe_b64decode", data=b"+/8=", validate=True, label="wrapper_url_std_ok"),
        Case(
            "b64decode",
            data=b"-_8=",
            altchars=b"-_",
            validate=True,
            label="wrapper_equiv_alt",
        ),
    ]
    wrapper_results = run_native(base64_cli, wrapper_cases)
    assert not wrapper_results[0]["ok"]
    assert native_category(wrapper_results[0]["error_message"]) == "alphabet"
    assert wrapper_results[1]["ok"] and wrapper_results[1]["value"] == b"abc"
    assert not wrapper_results[2]["ok"]
    assert native_category(wrapper_results[2]["error_message"]) == "alphabet"
    assert wrapper_results[3]["ok"] and wrapper_results[3]["value"] == b"\xfb\xff"
    assert wrapper_results[4]["ok"] and wrapper_results[4]["value"] == b"\xfb\xff"
    assert wrapper_results[5]["ok"] and wrapper_results[5]["value"] == b"\xfb\xff"
