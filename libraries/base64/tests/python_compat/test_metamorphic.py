"""Metamorphic and canonical-encoding property tests."""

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

SEED = 20261271


def _payloads(count: int = 150) -> list[bytes]:
    rng = random.Random(SEED)
    result: list[bytes] = []
    for index in range(count):
        length = rng.choice(
            [0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 55, 56, 57, 58, 63, 64, 114, 115, 255, 256]
        )
        if index % 3 == 0:
            data = bytes((position * 53 + 7) % 256 for position in range(length))
        elif index % 3 == 1:
            data = bytes(rng.getrandbits(8) for _ in range(length))
        else:
            data = b"\x00" * length
        result.append(data)
    return result


def _batch(binary: Path, cases: list[Case]) -> list[dict[str, object]]:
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
        result["value"] for result in _batch(binary, cases) if isinstance(result["value"], bytes)
    ]


def _encode(binary: Path, op: str, payloads: list[bytes], **options: object) -> list[bytes]:
    return _values(
        binary,
        [
            Case(
                op=op,
                data=data,
                label=f"meta_{op}_enc_{index}",
                category="metamorphic",
                **options,
            )
            for index, data in enumerate(payloads)
        ],
    )


def test_base64_alphabet_transformations(base64_cli: Path) -> None:
    payloads = _payloads()
    standard = _encode(base64_cli, "b64encode", payloads)
    urlsafe = _encode(base64_cli, "urlsafe_b64encode", payloads)
    alt = _encode(base64_cli, "b64encode", payloads, altchars=b"!?")
    for std, url, alternative in zip(standard, urlsafe, alt, strict=True):
        assert std.translate(bytes.maketrans(b"+/", b"-_")) == url
        assert std.translate(bytes.maketrans(b"+/", b"!?")) == alternative
        assert set(url) <= set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_=")
        assert set(alternative) <= set(
            b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?="
        )

    decoded_url = _values(
        base64_cli,
        [
            Case(
                op="urlsafe_b64decode",
                data=text,
                label=f"meta_urlsafe_dec_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(urlsafe)
        ],
    )
    decoded_alt = _values(
        base64_cli,
        [
            Case(
                op="b64decode",
                data=text,
                altchars=b"!?",
                label=f"meta_alt_dec_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(alt)
        ],
    )
    # standard characters remain accepted by the URL-safe decoder
    decoded_mixed = _values(
        base64_cli,
        [
            Case(
                op="urlsafe_b64decode",
                data=text.replace(b"-", b"+").replace(b"_", b"/"),
                label=f"meta_mixed_dec_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(urlsafe)
        ],
    )
    assert decoded_url == payloads
    assert decoded_alt == payloads
    assert decoded_mixed == payloads


def test_base16_base32_metamorphic(base64_cli: Path) -> None:
    payloads = _payloads()
    encoded = _encode(base64_cli, "b16encode", payloads)
    for data, text in zip(payloads, encoded, strict=True):
        assert text == data.hex().upper().encode("ascii")
        assert set(text) <= set(b"0123456789ABCDEF")

    standard = _encode(base64_cli, "b32encode", payloads)
    hex_encoded = _encode(base64_cli, "b32hexencode", payloads)
    for text, hex_text in zip(standard, hex_encoded, strict=True):
        assert len(text) % 8 == 0
        assert len(hex_text) % 8 == 0
        assert set(text) <= set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567=")
        assert set(hex_text) <= set(b"0123456789ABCDEFGHIJKLMNOPQRSTUV=")

    lower_decoded = _values(
        base64_cli,
        [
            Case(
                op="b32decode",
                data=text.lower(),
                casefold=True,
                label=f"meta_b32_fold_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(standard)
        ],
    )
    assert lower_decoded == payloads
    hex_lower_decoded = _values(
        base64_cli,
        [
            Case(
                op="b32hexdecode",
                data=text.lower(),
                casefold=True,
                label=f"meta_b32hex_fold_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(hex_encoded)
        ],
    )
    assert hex_lower_decoded == payloads

    mapped_inputs = [text.replace(b"O", b"0").replace(b"I", b"1") for text in standard]
    mapped_decoded = _values(
        base64_cli,
        [
            Case(
                op="b32decode",
                data=text,
                map01=b"I",
                label=f"meta_b32_map01_I_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(mapped_inputs)
        ],
    )
    assert mapped_decoded == payloads


def test_ascii85_shorthand_and_framing_equivalence(base64_cli: Path) -> None:
    fixed_cases = [
        Case(op="a85encode", data=b"\x00" * 4, label="a85_zero4", category="metamorphic"),
        Case(
            op="a85encode",
            data=b"\x00" * 4,
            pad=True,
            label="a85_zero4_pad",
            category="metamorphic",
        ),
        Case(
            op="a85encode",
            data=b"\x00" * 8,
            label="a85_zero8",
            category="metamorphic",
        ),
        Case(op="a85encode", data=b"\x00", label="a85_zero1", category="metamorphic"),
        Case(op="a85encode", data=b"\x00\x00", label="a85_zero2", category="metamorphic"),
        Case(
            op="a85encode",
            data=b"\x00\x00\x00",
            label="a85_zero3",
            category="metamorphic",
        ),
        Case(
            op="a85encode",
            data=b"    ",
            foldspaces=True,
            label="a85_spaces_fold",
            category="metamorphic",
        ),
        Case(op="a85decode", data=b"z", label="a85_decode_z", category="metamorphic"),
        Case(
            op="a85decode",
            data=b"y",
            foldspaces=True,
            label="a85_decode_y",
            category="metamorphic",
        ),
    ]
    results = _batch(base64_cli, fixed_cases)
    values = [result["value"] for result in results]
    assert values[0] == b"z"
    assert values[1] == b"z"
    assert values[2] == b"zz"
    assert values[3] == b"!!"
    assert values[4] == b"!!!"
    assert values[5] == b"!!!!"
    assert values[6] == b"y"
    assert values[7] == b"\x00\x00\x00\x00"
    assert values[8] == b"    "

    payloads = _payloads()
    adobe = _encode(base64_cli, "a85encode", payloads, adobe=True)
    wrapped = _encode(base64_cli, "a85encode", payloads, wrapcol=5)
    for text, wrapped_text in zip(adobe, wrapped, strict=True):
        assert text.startswith(b"<~")
        assert text.endswith(b"~>")
        assert all(len(line) <= 5 for line in wrapped_text.split(b"\n"))

    decoded_adobe = _values(
        base64_cli,
        [
            Case(
                op="a85decode",
                data=text,
                adobe=True,
                label=f"meta_a85_adobe_dec_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(adobe)
        ],
    )
    decoded_wrapped = _values(
        base64_cli,
        [
            Case(
                op="a85decode",
                data=text,
                label=f"meta_a85_wrap_dec_{index}",
                category="metamorphic",
            )
            for index, text in enumerate(wrapped)
        ],
    )
    assert decoded_adobe == payloads
    assert decoded_wrapped == payloads


def test_base85_block_properties(base64_cli: Path) -> None:
    fixed = _batch(
        base64_cli,
        [
            Case(
                op="b85encode",
                data=b"\x00\x00\x00\x00",
                label="b85_zero_block",
                category="metamorphic",
            ),
            Case(
                op="b85encode",
                data=b"\xff\xff\xff\xff",
                label="b85_max_block",
                category="metamorphic",
            ),
        ],
    )
    assert fixed[0]["value"] == b"00000"
    assert fixed[1]["value"] == b"|NsC0"

    payloads = _payloads()
    plain = _encode(base64_cli, "b85encode", payloads)
    padded = _encode(base64_cli, "b85encode", payloads, pad=True)
    for data, text, padded_text in zip(payloads, plain, padded, strict=True):
        remainder = len(data) % 4
        assert len(text) == 5 * (len(data) // 4) + (remainder + 1 if remainder else 0)
        assert len(padded_text) == 5 * math.ceil(len(data) / 4)
        assert len(padded_text) % 5 == 0
    assert (
        _values(
            base64_cli,
            [
                Case(
                    op="b85decode",
                    data=text,
                    label=f"meta_b85_dec_{index}",
                    category="metamorphic",
                )
                for index, text in enumerate(plain)
            ],
        )
        == payloads
    )


def test_multiline_chunk_equivalence(base64_cli: Path) -> None:
    payloads = _payloads()
    encoded = _encode(base64_cli, "encodebytes", payloads)
    for data, text in zip(payloads, encoded, strict=True):
        if not data:
            assert text == b""
            continue
        expected_chunks = []
        for offset in range(0, len(data), 57):
            chunk = data[offset : offset + 57]
            encoded_chunk = _encode(base64_cli, "b64encode", [chunk])[0]
            expected_chunks.append(encoded_chunk)
        expected = b"".join(chunk + b"\n" for chunk in expected_chunks)
        assert text == expected
        lines = text[:-1].split(b"\n")
        assert all(len(line) <= 76 for line in lines)


def test_canonical_reencoding_stable(base64_cli: Path) -> None:
    payloads = _payloads()
    families = [
        ("b16encode", "b16decode"),
        ("b32encode", "b32decode"),
        ("b32hexencode", "b32hexdecode"),
        ("b64encode", "b64decode"),
        ("urlsafe_b64encode", "urlsafe_b64decode"),
        ("b85encode", "b85decode"),
        ("a85encode", "a85decode"),
    ]
    for encode_op, decode_op in families:
        first = _encode(base64_cli, encode_op, payloads)
        decoded = _values(
            base64_cli,
            [
                Case(
                    op=decode_op,
                    data=text,
                    label=f"meta_canon_dec_{decode_op}_{index}",
                    category="metamorphic",
                )
                for index, text in enumerate(first)
            ],
        )
        assert decoded == payloads
        second = _values(
            base64_cli,
            [
                Case(
                    op=encode_op,
                    data=data,
                    label=f"meta_canon_enc_{encode_op}_{index}",
                    category="metamorphic",
                )
                for index, data in enumerate(decoded)
            ],
        )
        assert second == first
