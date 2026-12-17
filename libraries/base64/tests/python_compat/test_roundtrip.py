"""Independent round-trip and structural property tests for all families."""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.mojo_runner import run_native  # noqa: E402
from support.serialization import Case  # noqa: E402

PAYLOAD_COUNT = 300
ROUNDTRIP_SEED = 20261270


def _payloads(count: int = PAYLOAD_COUNT) -> list[bytes]:
    rng = random.Random(ROUNDTRIP_SEED)
    boundary = [
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        15,
        16,
        31,
        32,
        55,
        56,
        57,
        58,
        63,
        64,
        76,
        114,
        115,
        127,
        128,
        255,
        256,
        512,
        1024,
    ]
    result: list[bytes] = []
    for index in range(count):
        length = boundary[index] if index < len(boundary) else rng.randrange(0, 300)
        mode = index % 5
        if mode == 0:
            data = bytes((position * 37 + 11) % 256 for position in range(length))
        elif mode == 1:
            data = b"\x00" * length
        elif mode == 2:
            data = bytes([index % 256]) * length
        elif mode == 3:
            data = bytes(rng.getrandbits(8) for _ in range(length))
        else:
            data = bytes(position % 256 for position in range(length))
        result.append(data)
    return result


def _run_ok(binary: Path, cases: list[Case]) -> list[dict[str, object]]:
    results = run_native(binary, cases)
    failures = [
        f"{case.label}: {result}"
        for case, result in zip(cases, results, strict=True)
        if not result["ok"]
    ]
    assert not failures, "unexpected native failures:\n" + "\n".join(failures[:10])
    return results


def _values(binary: Path, cases: list[Case]) -> list[bytes]:
    return [
        result["value"] for result in _run_ok(binary, cases) if isinstance(result["value"], bytes)
    ]


def _encoded_and_decoded(
    binary: Path,
    encode_op: str,
    decode_op: str,
    payloads: list[bytes],
    encode_options: list[dict[str, object]] | None = None,
    decode_options: list[dict[str, object]] | None = None,
) -> list[bytes]:
    encode_cases = []
    decode_cases = []
    for index, data in enumerate(payloads):
        options = encode_options[index] if encode_options is not None else {}
        encode_cases.append(
            Case(
                op=encode_op,
                data=data,
                label=f"rt_enc_{encode_op}_{index}",
                category="roundtrip",
                seed=ROUNDTRIP_SEED,
                index=index,
                **options,
            )
        )
    encoded_values = _values(binary, encode_cases)
    for index, encoded in enumerate(encoded_values):
        options = decode_options[index] if decode_options is not None else {}
        decode_cases.append(
            Case(
                op=decode_op,
                data=encoded,
                label=f"rt_dec_{decode_op}_{index}",
                category="roundtrip",
                seed=ROUNDTRIP_SEED,
                index=index,
                **options,
            )
        )
    return _values(binary, decode_cases)


def test_base16_roundtrip_and_uppercase(base64_cli: Path) -> None:
    payloads = _payloads()
    encoded = _values(
        base64_cli,
        [
            Case(
                op="b16encode",
                data=data,
                label=f"b16_rt_enc_{index}",
                category="roundtrip",
            )
            for index, data in enumerate(payloads)
        ],
    )
    alphabet = set(b"0123456789ABCDEF")
    for data, text in zip(payloads, encoded, strict=True):
        assert len(text) == 2 * len(data)
        assert set(text) <= alphabet
        assert text == data.hex().upper().encode("ascii")
    decoded = _values(
        base64_cli,
        [
            Case(op="b16decode", data=text, label=f"b16_rt_dec_{index}", category="roundtrip")
            for index, text in enumerate(encoded)
        ],
    )
    assert decoded == payloads

    lower_decoded = _values(
        base64_cli,
        [
            Case(
                op="b16decode",
                data=text.lower(),
                casefold=True,
                label=f"b16_rt_lower_{index}",
                category="roundtrip",
            )
            for index, text in enumerate(encoded)
        ],
    )
    assert lower_decoded == payloads


def test_base32_roundtrip_casefold_and_alphabets(base64_cli: Path) -> None:
    payloads = _payloads()
    for encode_op, decode_op, alphabet in [
        ("b32encode", "b32decode", set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567=")),
        (
            "b32hexencode",
            "b32hexdecode",
            set(b"0123456789ABCDEFGHIJKLMNOPQRSTUV="),
        ),
    ]:
        encoded = _values(
            base64_cli,
            [
                Case(
                    op=encode_op,
                    data=data,
                    label=f"{encode_op}_rt_enc_{index}",
                    category="roundtrip",
                )
                for index, data in enumerate(payloads)
            ],
        )
        for data, text in zip(payloads, encoded, strict=True):
            assert len(text) % 8 == 0
            assert set(text) <= alphabet
            assert len(text) == 8 * math.ceil(len(data) / 5)
        decoded = _values(
            base64_cli,
            [
                Case(
                    op=decode_op,
                    data=text,
                    label=f"{decode_op}_rt_dec_{index}",
                    category="roundtrip",
                )
                for index, text in enumerate(encoded)
            ],
        )
        assert decoded == payloads

        # Lowercase input is accepted only with casefold=True.
        lower_pairs = [
            (data, text.lower())
            for data, text in zip(payloads, encoded, strict=True)
            if text.lower() != text
        ]
        folded = _values(
            base64_cli,
            [
                Case(
                    op=decode_op,
                    data=text,
                    casefold=True,
                    label=f"{decode_op}_rt_fold_{index}",
                    category="roundtrip",
                )
                for index, (_, text) in enumerate(lower_pairs)
            ],
        )
        assert folded == [data for data, _ in lower_pairs]
        rejected_cases = [
            Case(
                op=decode_op,
                data=text,
                casefold=False,
                label=f"{decode_op}_rt_reject_lower_{index}",
                category="roundtrip",
            )
            for index, (_, text) in enumerate(lower_pairs)
        ]
        rejected = run_native(base64_cli, rejected_cases)
        assert all(not result["ok"] for result in rejected)
        assert all("alphabet:" in result["error_message"] for result in rejected)


def test_base64_roundtrip_standard_urlsafe_altchars(base64_cli: Path) -> None:
    payloads = _payloads()
    for encode_op, decode_op in [
        ("b64encode", "b64decode"),
        ("standard_b64encode", "standard_b64decode"),
        ("urlsafe_b64encode", "urlsafe_b64decode"),
    ]:
        encoded = _values(
            base64_cli,
            [
                Case(
                    op=encode_op,
                    data=data,
                    label=f"{encode_op}_rt_enc_{index}",
                    category="roundtrip",
                )
                for index, data in enumerate(payloads)
            ],
        )
        decoded = _values(
            base64_cli,
            [
                Case(
                    op=decode_op,
                    data=text,
                    label=f"{decode_op}_rt_dec_{index}",
                    category="roundtrip",
                )
                for index, text in enumerate(encoded)
            ],
        )
        assert decoded == payloads
        strict_options: dict[str, object] = {"validate": True}
        if encode_op == "urlsafe_b64encode":
            strict_options["altchars"] = b"-_"
        strict_decoded = _values(
            base64_cli,
            [
                Case(
                    op="b64decode",
                    data=text,
                    label=f"b64_strict_rt_{index}",
                    category="roundtrip",
                    **strict_options,
                )
                for index, text in enumerate(encoded)
            ],
        )
        assert strict_decoded == payloads

    altchars = b"*$"
    alt_encoded = _values(
        base64_cli,
        [
            Case(
                op="b64encode",
                data=data,
                altchars=altchars,
                label=f"b64_alt_rt_enc_{index}",
                category="roundtrip",
            )
            for index, data in enumerate(payloads)
        ],
    )
    alt_decoded = _values(
        base64_cli,
        [
            Case(
                op="b64decode",
                data=text,
                altchars=altchars,
                label=f"b64_alt_rt_dec_{index}",
                category="roundtrip",
            )
            for index, text in enumerate(alt_encoded)
        ],
    )
    assert alt_decoded == payloads


def test_multiline_roundtrip_and_line_layout(base64_cli: Path) -> None:
    payloads = _payloads()
    encoded = _values(
        base64_cli,
        [
            Case(
                op="encodebytes",
                data=data,
                label=f"encodebytes_rt_enc_{index}",
                category="roundtrip",
            )
            for index, data in enumerate(payloads)
        ],
    )
    for data, text in zip(payloads, encoded, strict=True):
        if not data:
            assert text == b""
            continue
        assert text.endswith(b"\n")
        lines = text[:-1].split(b"\n")
        assert len(lines) == math.ceil(len(data) / 57)
        assert all(len(line) <= 76 for line in lines)
        assert all(len(line) % 4 == 0 for line in lines)
        assert all(len(line) == 76 for line in lines[:-1])
    decoded = _values(
        base64_cli,
        [
            Case(
                op="decodebytes",
                data=text,
                label=f"decodebytes_rt_dec_{index}",
                category="roundtrip",
            )
            for index, text in enumerate(encoded)
        ],
    )
    assert decoded == payloads


def _base85_alphabet() -> set[int]:
    return set(
        b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~"
    )


def test_base85_roundtrip_and_padding(base64_cli: Path) -> None:
    payloads = _payloads()
    alphabet = _base85_alphabet()
    encoded = _values(
        base64_cli,
        [
            Case(
                op="b85encode",
                data=data,
                label=f"b85_rt_enc_{index}",
                category="roundtrip",
            )
            for index, data in enumerate(payloads)
        ],
    )
    for data, text in zip(payloads, encoded, strict=True):
        remainder = len(data) % 4
        expected_length = 5 * (len(data) // 4) + (remainder + 1 if remainder else 0)
        assert len(text) == expected_length
        assert set(text) <= alphabet
    decoded = _values(
        base64_cli,
        [
            Case(
                op="b85decode",
                data=text,
                label=f"b85_rt_dec_{index}",
                category="roundtrip",
            )
            for index, text in enumerate(encoded)
        ],
    )
    assert decoded == payloads

    padded = _values(
        base64_cli,
        [
            Case(
                op="b85encode",
                data=data,
                pad=True,
                label=f"b85_pad_rt_enc_{index}",
                category="roundtrip",
            )
            for index, data in enumerate(payloads)
        ],
    )
    for data, text in zip(payloads, padded, strict=True):
        assert len(text) == 5 * math.ceil(len(data) / 4)
        assert len(text) % 5 == 0
        assert set(text) <= alphabet
    padded_decoded = _values(
        base64_cli,
        [
            Case(
                op="b85decode",
                data=text,
                label=f"b85_pad_rt_dec_{index}",
                category="roundtrip",
            )
            for index, text in enumerate(padded)
        ],
    )
    for data, out in zip(payloads, padded_decoded, strict=True):
        padding = (-len(data)) % 4
        assert out[: len(data)] == data
        assert out[len(data) :] == b"\x00" * padding


def test_ascii85_roundtrip_and_options(base64_cli: Path) -> None:
    payloads = _payloads()
    option_sets = [
        {},
        {"foldspaces": True},
        {"adobe": True},
        {"wrapcol": 7},
        {"wrapcol": 7, "adobe": True},
        {"wrapcol": -1},
        {"pad": True},
        {"foldspaces": True, "adobe": True, "wrapcol": 5},
    ]
    for option_index, options in enumerate(option_sets):
        encoded = _values(
            base64_cli,
            [
                Case(
                    op="a85encode",
                    data=data,
                    label=f"a85_rt_enc_{option_index}_{index}",
                    category="roundtrip",
                    **options,
                )
                for index, data in enumerate(payloads)
            ],
        )
        decode_options: dict[str, object] = {}
        if options.get("foldspaces"):
            decode_options["foldspaces"] = True
        if options.get("adobe"):
            decode_options["adobe"] = True
        decoded = _values(
            base64_cli,
            [
                Case(
                    op="a85decode",
                    data=text,
                    label=f"a85_rt_dec_{option_index}_{index}",
                    category="roundtrip",
                    **decode_options,
                )
                for index, text in enumerate(encoded)
            ],
        )
        if options.get("pad"):
            for data, out in zip(payloads, decoded, strict=True):
                padding = (-len(data)) % 4
                assert out[: len(data)] == data
                assert out[len(data) :] == b"\x00" * padding
        else:
            assert decoded == payloads
        if options.get("adobe"):
            for text in encoded:
                assert text.startswith(b"<~")
                assert text.endswith(b"~>")
        wrapcol = options.get("wrapcol", 0)
        if wrapcol:
            width = max(2 if options.get("adobe") else 1, wrapcol)
            for text in encoded:
                assert all(len(line) <= width for line in text.split(b"\n"))
