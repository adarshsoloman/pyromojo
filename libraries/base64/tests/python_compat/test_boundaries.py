"""Boundary-length and large-payload differential checks."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.campaign import assert_campaign_ok, run_campaign  # noqa: E402
from support.random_cases import boundary_cases  # noqa: E402
from support.serialization import Case  # noqa: E402

LARGE_SIZE = 256 * 1024


def test_boundary_length_matrix_matches_cpython(base64_cli: Path) -> None:
    cases = boundary_cases()
    result = run_campaign(base64_cli, cases)
    assert result.reference_ok == len(cases)
    assert_campaign_ok(result, expected_total=len(cases))


def test_large_payloads_match_cpython(base64_cli: Path) -> None:
    raw = bytes((index * 131 + 17) % 256 for index in range(LARGE_SIZE))
    encoded_cases = [
        ("b16encode", raw, {}),
        ("b16decode", base64.b16encode(raw), {}),
        ("b32encode", raw, {}),
        ("b32decode", base64.b32encode(raw), {}),
        ("b32hexencode", raw, {}),
        ("b32hexdecode", base64.b32hexencode(raw), {}),
        ("b64encode", raw, {}),
        ("b64decode", base64.b64encode(raw), {}),
        ("urlsafe_b64encode", raw, {}),
        ("urlsafe_b64decode", base64.urlsafe_b64encode(raw), {}),
        ("encodebytes", raw, {}),
        ("decodebytes", base64.encodebytes(raw), {}),
        ("b85encode", raw, {}),
        ("b85decode", base64.b85encode(raw), {}),
        ("a85encode", raw, {}),
        ("a85decode", base64.a85encode(raw), {}),
    ]
    cases: list[Case] = []
    for op, data, options in encoded_cases:
        cases.append(
            Case(
                op=op,
                data=data,
                label=f"large_{op}",
                category="large_payload",
                seed=20261261,
                index=len(cases),
                **options,
            )
        )
    malformed_cases = [
        (
            "b16decode",
            base64.b16encode(raw)[:-1] + b"G",
            {},
            "large_b16_invalid_tail",
        ),
        (
            "b32decode",
            base64.b32encode(raw)[:LARGE_SIZE] + b"!" + base64.b32encode(raw)[LARGE_SIZE + 1 :],
            {},
            "large_b32_invalid_middle",
        ),
        (
            "b64decode",
            base64.b64encode(raw)[:100] + b"\n" + base64.b64encode(raw)[100:],
            {},
            "large_b64_permissive_newline",
        ),
        (
            "b64decode",
            base64.b64encode(raw)[:100] + b"\n" + base64.b64encode(raw)[100:],
            {"validate": True},
            "large_b64_strict_newline",
        ),
        (
            "b85decode",
            base64.b85encode(raw)[:-1] + b'"',
            {},
            "large_b85_invalid_tail",
        ),
        (
            "a85decode",
            base64.a85encode(raw)[:1000] + b"\xff" + base64.a85encode(raw)[1000:],
            {},
            "large_a85_invalid_middle",
        ),
    ]
    for op, data, options, label in malformed_cases:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category="large_payload",
                seed=20261261,
                index=len(cases),
                **options,
            )
        )
    result = run_campaign(base64_cli, cases, chunk_size=8)
    assert result.reference_ok == len(encoded_cases) + 1
    assert_campaign_ok(result, expected_total=len(cases))
