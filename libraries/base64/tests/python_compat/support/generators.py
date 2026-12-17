"""Deterministic golden vector corpus for base64 v0.1.0 (Stage 3)."""

from __future__ import annotations

import base64
import itertools
import random

from .serialization import Case


def _seq(length: int) -> bytes:
    return bytes(index % 256 for index in range(length))


def _pattern(length: int) -> bytes:
    return bytes((index * 37 + 11) % 256 for index in range(length))


def _rand_bytes(rng: random.Random, length: int) -> bytes:
    return bytes(rng.getrandbits(8) for _ in range(length))


def _base16_cases() -> list[Case]:
    cases: list[Case] = []

    def add(op: str, data: bytes, label: str, category: str, **options: object) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261230,
                index=len(cases),
                **options,
            )
        )

    for value in range(256):
        add(
            "b16encode",
            bytes([value]),
            f"b16encode_single_{value:02x}",
            "base16",
        )
        add(
            "b16decode",
            f"{value:02X}".encode("ascii"),
            f"b16decode_single_{value:02x}",
            "base16",
        )
    add("b16encode", bytes(range(256)), "b16encode_all_bytes", "base16")
    add(
        "b16decode",
        bytes(range(256)).hex().upper().encode("ascii"),
        "b16decode_all_bytes",
        "base16",
    )

    for length in [
        0,
        1,
        2,
        3,
        4,
        5,
        7,
        8,
        15,
        16,
        31,
        32,
        63,
        64,
        127,
        128,
        255,
        256,
        512,
        1024,
        4096,
    ]:
        raw = _seq(length) if length <= 256 else _pattern(length)
        add(
            "b16encode",
            raw,
            f"b16encode_len_{length}",
            "base16" if length <= 256 else "boundaries",
        )
        add(
            "b16decode",
            raw.hex().upper().encode("ascii"),
            f"b16decode_len_{length}",
            "base16" if length <= 256 else "boundaries",
        )

    rng = random.Random(20261231)
    for index in range(20):
        length = rng.choice([0, 1, 2, 3, 5, 7, 15, 31, 63, 127, 255, 1024])
        raw = _rand_bytes(rng, length)
        add("b16encode", raw, f"b16encode_random_{index}", "base16")
        add(
            "b16decode",
            raw.hex().upper().encode("ascii"),
            f"b16decode_random_{index}",
            "base16",
        )

    lower_and_mixed = [
        (b"0102abcdef", "lowercase"),
        (b"DEADbeef", "mixed"),
        (b"abcdef", "lowercase_even"),
        (b"abc", "lowercase_odd"),
        (b"ABC", "uppercase_odd"),
        (b"A", "one_odd"),
        (b"0", "digit_odd"),
        (b"", "empty"),
    ]
    for text, name in lower_and_mixed:
        for casefold in (False, True):
            category = (
                "errors" if casefold is False and any(97 <= b <= 102 for b in text) else "base16"
            )
            add(
                "b16decode",
                text,
                f"b16decode_{name}_casefold_{casefold}",
                category,
                casefold=casefold,
            )
    invalid = [
        b"01G",
        b"0G",
        b"G",
        b"g",
        b"0g",
        b"gg",
        b"01 02",
        b"01\n02",
        b"0x41",
        b"00\x00",
        b"00\xff",
        b"\x00",
        b"\xff",
        b"ABCDEFG",
        b"1234567890ABCDEFZ",
        b"0123456789abcdefz",
        b"!" * 8,
    ]
    for index, text in enumerate(invalid):
        for casefold in (False, True):
            add(
                "b16decode",
                text,
                f"b16decode_invalid_{index}_casefold_{casefold}",
                "errors",
                casefold=casefold,
            )
    return cases


def _base32_cases() -> list[Case]:
    cases: list[Case] = []

    def add(op: str, data: bytes, label: str, category: str, **options: object) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261232,
                index=len(cases),
                **options,
            )
        )

    handle_ops = [
        ("b32encode", "b32decode", base64.b32encode),
        ("b32hexencode", "b32hexdecode", base64.b32hexencode),
    ]
    lengths = list(range(0, 41)) + [55, 56, 57, 58, 64, 76, 114, 115, 127, 128, 255, 256, 512, 1024]
    for encode_op, decode_op, encode_fn in handle_ops:
        alphabet = "base32hex" if "hex" in decode_op else "base32"
        for length in lengths:
            raw = _seq(length) if length <= 256 else _pattern(length)
            add(
                encode_op,
                raw,
                f"{encode_op}_len_{length}",
                alphabet if length <= 256 else "boundaries",
            )
            add(
                decode_op,
                encode_fn(raw),
                f"{decode_op}_len_{length}",
                alphabet if length <= 256 else "boundaries",
            )

    vectors = [
        b"",
        b"f",
        b"fo",
        b"foo",
        b"foob",
        b"fooba",
        b"foobar",
        b"www.python.org",
    ]
    for index, raw in enumerate(vectors):
        for encode_op, decode_op, encode_fn in handle_ops:
            add(
                encode_op,
                raw,
                f"{encode_op}_vector_{index}",
                "base32" if "hex" not in decode_op else "base32hex",
            )
            add(
                decode_op,
                encode_fn(raw),
                f"{decode_op}_vector_{index}",
                "base32" if "hex" not in decode_op else "base32hex",
            )

    mixed_cases = [
        b"me======",
        b"MZXW6=== ",
        b"mzxw6===",
        b"MzxW6===",
        b"c5h66p35",
        b"C5H66p35",
        b"cpnmuoj1",
        b"CPNMUOJ1",
    ]
    for index, text in enumerate(mixed_cases):
        for casefold in (False, True):
            add(
                "b32decode",
                text,
                f"b32decode_case_{index}_{casefold}",
                "base32",
                casefold=casefold,
            )
            add(
                "b32hexdecode",
                text,
                f"b32hexdecode_case_{index}_{casefold}",
                "base32hex",
                casefold=casefold,
            )

    map01_inputs = [
        b"M1023456",
        b"MZXW6YTB",
        b"ME======",
        b"ME=====1",
        b"abcdefg1",
        b"m1023456",
        b"0=======",
        b"1=======",
        b"11111111",
        b"00000000",
        b"M0123456",
    ]
    map01_values: list[bytes | None] = [
        None,
        b"I",
        b"L",
        b"=",
        b"0",
        b"1",
        b"a",
        b"\x00",
        b"\xff",
        b" ",
    ]
    for input_index, text in enumerate(map01_inputs):
        for map01_index, map01 in enumerate(map01_values):
            for casefold in (False, True):
                if input_index > 5 and map01_index > 4:
                    continue
                add(
                    "b32decode",
                    text,
                    f"b32decode_map01_{input_index}_{map01_index}_{casefold}",
                    "base32",
                    map01=map01,
                    casefold=casefold,
                )

    for map01 in [b"", b"LL", b"123"]:
        for data in [b"abc", b"M1023456", b"ME======"]:
            add(
                "b32decode",
                data,
                f"b32decode_bad_map01_{len(map01)}_{len(data)}",
                "errors",
                map01=map01,
            )

    padding_cases = [
        b"ME",
        b"ME=",
        b"ME==",
        b"ME===",
        b"ME====",
        b"ME=====",
        b"ME=======",
        b"========",
        b"=======",
        b"MFRGG",
        b"MFRGG===",
        b"MFRGG====",
        b"MZXW6===",
        b"MZXW6====",
        b"MZXW6==",
        b"MZXW6YQ=",
        b"MZXW6YQ",
        b"MZXW6YTBOI======",
        b"MZXW6YTBOI=====",
        b"MZXW6YTBOI======",
    ]
    for index, text in enumerate(padding_cases):
        add("b32decode", text, f"b32decode_padding_{index}", "base32")
        add("b32hexdecode", text, f"b32hexdecode_padding_{index}", "base32hex")

    invalid_texts = [
        b"ME======",
        b"0========",
        b"1========",
        b"ME!!!!!!",
        b"ME=====!",
        b"!=======",
        b"ME \n====",
        b"ME\n=====",
        b"\x00=======",
        b"\xff=======",
        b"me======",
    ]
    for index, text in enumerate(invalid_texts):
        for casefold in (False, True):
            add(
                "b32decode",
                text,
                f"b32decode_invalid_{index}_{casefold}",
                "errors",
                casefold=casefold,
            )
            add(
                "b32hexdecode",
                text,
                f"b32hexdecode_invalid_{index}_{casefold}",
                "errors",
                casefold=casefold,
            )
    return cases


def _base64_cases() -> list[Case]:
    cases: list[Case] = []

    def add(
        op: str,
        data: bytes,
        label: str,
        category: str,
        notes: str = "",
        **options: object,
    ) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261233,
                index=len(cases),
                notes=notes,
                **options,
            )
        )

    short_lengths = list(range(0, 17))
    long_lengths = [
        31,
        32,
        40,
        55,
        56,
        57,
        58,
        64,
        74,
        75,
        76,
        77,
        114,
        115,
        127,
        128,
        255,
        256,
        512,
        1024,
        4096,
    ]
    for length in short_lengths:
        raw = _seq(length)
        add("b64encode", raw, f"b64encode_len_{length}", "base64")
        add("b64decode", base64.b64encode(raw), f"b64decode_len_{length}", "base64")
        add("urlsafe_b64encode", raw, f"urlsafe_b64encode_len_{length}", "urlsafe")
        add(
            "urlsafe_b64decode",
            base64.urlsafe_b64encode(raw),
            f"urlsafe_b64decode_len_{length}",
            "urlsafe",
        )
        add("standard_b64encode", raw, f"standard_b64encode_len_{length}", "base64")
        add(
            "standard_b64decode",
            base64.standard_b64encode(raw),
            f"standard_b64decode_len_{length}",
            "base64",
        )
    for length in long_lengths:
        raw = _pattern(length)
        category = "base64" if length <= 256 else "boundaries"
        add("b64encode", raw, f"b64encode_len_{length}", category)
        add("b64decode", base64.b64encode(raw), f"b64decode_len_{length}", category)
        add("urlsafe_b64encode", raw, f"urlsafe_b64encode_len_{length}", category)
        add(
            "urlsafe_b64decode",
            base64.urlsafe_b64encode(raw),
            f"urlsafe_b64decode_len_{length}",
            category,
        )

    rng = random.Random(20261234)
    for index in range(20):
        length = rng.choice([0, 1, 2, 3, 5, 7, 15, 31, 63, 127, 255, 1024])
        raw = _rand_bytes(rng, length)
        add("b64encode", raw, f"b64encode_random_{index}", "base64")
        add("b64decode", base64.b64encode(raw), f"b64decode_random_{index}", "base64")
        add("urlsafe_b64encode", raw, f"urlsafe_b64encode_random_{index}", "urlsafe")
        add(
            "urlsafe_b64decode",
            base64.urlsafe_b64encode(raw),
            f"urlsafe_b64decode_random_{index}",
            "urlsafe",
        )

    altchar_inputs = [
        b"",
        b"f",
        b"fo",
        b"foo",
        b"\xfb\xff\xbe",
        b"\xd3V\xbeo\xf7\x1d",
        b"www.python.org",
        bytes(range(256)),
    ]
    altchars_values = [
        b"*$",
        b"-_",
        b"!?",
        b"+/",
        b"++",
        b"/+",
        b"==",
        b"=*",
        b"*=",
        b"\x00\xff",
    ]
    for input_index, raw in enumerate(altchar_inputs):
        for alt_index, altchars in enumerate(altchars_values):
            encoded = base64.b64encode(raw, altchars=altchars)
            add(
                "b64encode",
                raw,
                f"b64encode_alt_{input_index}_{alt_index}",
                "base64_altchars",
                altchars=altchars,
            )
            add(
                "b64decode",
                encoded,
                f"b64decode_alt_{input_index}_{alt_index}",
                "base64_altchars",
                altchars=altchars,
            )
            if alt_index < 3:
                add(
                    "b64decode",
                    encoded,
                    f"b64decode_alt_strict_{input_index}_{alt_index}",
                    "base64_altchars",
                    altchars=altchars,
                    validate=True,
                )
    for op in ["b64encode", "b64decode"]:
        for index, bad in enumerate([b"", b"*", b"***", b"abcd"]):
            add(
                op,
                b"ab",
                f"{op}_bad_altchars_{index}",
                "errors",
                altchars=bad,
            )

    # Systematic short-string matrix for permissive vs strict behavior.
    for length in range(0, 4):
        for product in itertools.product(b"YQ=!\n", repeat=length):
            text = bytes(product)
            for validate in (False, True):
                add(
                    "b64decode",
                    text,
                    f"b64decode_matrix_{length}_{len(cases)}",
                    "base64_validate" if validate else "base64",
                    validate=validate,
                )

    curated = [
        (b"YQ==", "valid_padded", "observed_quirks"),
        (b"YWI=", "valid_padded2", "base64"),
        (b"YWJj", "valid_unpadded_full", "base64"),
        (b"YQ", "missing_padding1", "errors"),
        (b"YQ=", "missing_padding2", "errors"),
        (b"YQ===", "excess_padding_one", "observed_quirks"),
        (b"YQ====", "excess_padding_two", "observed_quirks"),
        (b"YWJj====", "strict_accepts_extra_padding", "observed_quirks"),
        (b"YQ==YQ==", "data_after_padding", "observed_quirks"),
        (b"=YQ==", "leading_padding", "observed_quirks"),
        (b"==", "only_padding", "observed_quirks"),
        (b"Y=Q=", "discontinuous_padding", "observed_quirks"),
        (b"YQ=Q", "discontinuous_padding2", "observed_quirks"),
        (b"YWJjZ", "data_count_one_over", "observed_quirks"),
        (b"YWJjZg==", "valid_four_chars", "base64"),
        (b"YWJjZg===", "excess_after_full_quad", "observed_quirks"),
        (b"YWJj\n", "newline_strict", "observed_quirks"),
        (b"Y W J j", "whitespace", "observed_quirks"),
        (b"!YQ==", "non_alphabet_prefix", "observed_quirks"),
        (b"YW]3=", "permissive_discard", "observed_quirks"),
        (b"@@", "non_alphabet_only", "observed_quirks"),
        (b"!", "single_non_alphabet", "observed_quirks"),
        (b"++//", "standard_symbols", "base64"),
        (b"", "empty", "base64"),
    ]
    for _index, (text, name, category) in enumerate(curated):
        for validate in (False, True):
            add(
                "b64decode",
                text,
                f"b64decode_curated_{name}_{validate}",
                category,
                validate=validate,
            )

    # Padding-count sweep around small valid payloads.
    for raw in [b"a", b"ab", b"abc", b"abcd", b"abcde"]:
        encoded = base64.b64encode(raw)
        stripped = encoded.rstrip(b"=")
        for extra in range(0, 5):
            candidate = stripped + b"=" * (len(encoded) - len(stripped) + extra)
            for validate in (False, True):
                add(
                    "b64decode",
                    candidate,
                    f"b64decode_padsweep_{len(raw)}_{extra}_{validate}",
                    "base64_validate" if validate else "base64",
                    validate=validate,
                )

    for index, text in enumerate(
        [
            b"++//",
            b"++--//__",
            b"a-b_cd",
            b"a+b/cd",
            b"-_-_",
            b"____",
            b"----",
            b"++++",
            b"// __",
        ]
    ):
        add(
            "urlsafe_b64decode",
            text,
            f"urlsafe_mixed_{index}",
            "urlsafe",
        )
        add(
            "standard_b64decode",
            text,
            f"standard_decode_symbols_{index}",
            "base64",
        )

    for op in ["b64encode", "b64decode", "urlsafe_b64encode", "urlsafe_b64decode"]:
        for index, text in enumerate([b"", b"YQ==", b"YQ", b"YWJj", b"YW]3=", b"Y W J j"]):
            add(op, text, f"{op}_cross_{index}", "base64")
    return cases


def _multiline_cases() -> list[Case]:
    cases: list[Case] = []

    def add(op: str, data: bytes, label: str, category: str) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261235,
                index=len(cases),
            )
        )

    lengths = list(range(0, 121)) + [121, 127, 128, 170, 171, 228, 256, 512, 1024, 4096]
    for length in lengths:
        raw = _seq(length) if length <= 256 else _pattern(length)
        category = "multiline" if length <= 256 else "boundaries"
        add("encodebytes", raw, f"encodebytes_len_{length}", category)
        add(
            "decodebytes",
            base64.encodebytes(raw),
            f"decodebytes_encoded_len_{length}",
            category,
        )

    special = [
        b"",
        b"\n",
        b"\r\n",
        b"YQ==\n",
        b"YQ==\nYWI=\n",
        b"YQ==\nYWI=",
        b"YQ==YQ==",
        b"YQ==\r\nYQ==\r\n",
        b"YQ ==\n",
        b"Y Q = =\n",
        b"YQ==\n\nYQ==",
        b"YQ==\n!YQ==\n",
        b"d3d3LnB5dGhvbi5vcmc=\n",
        b"d3d3LnB5dGhvbi5vcmc=",
        b"YWJj\nZGVm\n",
        b"YWJj\nZGVm",
        b"!!!!\n",
        b"\x00\xff\n",
        b"====",
        b"YQ",
        b"YQ=",
    ]
    for index, text in enumerate(special):
        add("decodebytes", text, f"decodebytes_special_{index}", "multiline")

    for index, text in enumerate(
        [
            b"YQ==",
            b"YQ",
            b"YWJjZ",
            b"=YQ==",
            b"Y=Q=",
            b"YWJj====",
            b"YQ===",
            b"YQ== \t\nYQ==",
        ]
    ):
        add("encodebytes", text, f"encodebytes_input_text_{index}", "multiline")
    return cases


def _base85_cases() -> list[Case]:
    cases: list[Case] = []

    def add(op: str, data: bytes, label: str, category: str, **options: object) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261236,
                index=len(cases),
                **options,
            )
        )

    for length in range(0, 21):
        raw = _seq(length)
        for pad in (False, True):
            add(
                "b85encode",
                raw,
                f"b85encode_len_{length}_pad_{pad}",
                "base85",
                pad=pad,
            )
            add(
                "b85decode",
                base64.b85encode(raw, pad=pad),
                f"b85decode_len_{length}_pad_{pad}",
                "base85",
            )
    for value in range(256):
        raw = bytes([value])
        add(
            "b85encode",
            raw,
            f"b85encode_single_{value:02x}_nopad",
            "base85",
        )
        add(
            "b85encode",
            raw,
            f"b85encode_single_{value:02x}_pad",
            "base85",
            pad=True,
        )
        add(
            "b85decode",
            base64.b85encode(raw),
            f"b85decode_single_{value:02x}",
            "base85",
        )
    for length in [31, 32, 33, 34, 35, 55, 56, 57, 63, 64, 65, 127, 128, 255, 256, 512, 1024, 4096]:
        raw = _seq(length) if length <= 256 else _pattern(length)
        category = "base85" if length <= 256 else "boundaries"
        for pad in (False, True):
            add(
                "b85encode",
                raw,
                f"b85encode_len_{length}_pad_{pad}",
                category,
                pad=pad,
            )
            add(
                "b85decode",
                base64.b85encode(raw, pad=pad),
                f"b85decode_len_{length}_pad_{pad}",
                category,
            )
    rng = random.Random(20261237)
    for index in range(40):
        length = rng.choice([0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128])
        raw = _rand_bytes(rng, length)
        pad = bool(rng.randrange(2))
        add("b85encode", raw, f"b85encode_random_{index}", "base85", pad=pad)
        add(
            "b85decode",
            base64.b85encode(raw, pad=pad),
            f"b85decode_random_{index}",
            "base85",
        )

    invalid_inputs = [
        b"0000\x00",
        b"\x00",
        b"\xff",
        b" ",
        b" \n\t",
        b"0000 ",
        b" 0000",
        b'"',
        b"'",
        b"/",
        b":",
        b",",
        b".0",
        b"0000.0",
        b"\x7f",
        b"\x80",
    ]
    for index, text in enumerate(invalid_inputs):
        add("b85decode", text, f"b85decode_invalid_{index}", "errors")

    overflow_inputs = [
        b"|NsC1",
        b"|",
        b"~",
        b"~" * 2,
        b"~" * 3,
        b"~" * 4,
        b"~" * 5,
        b"~" * 8,
        b"}}}}",
        b"}}}}}",
        b"}}}}}}",
        b"{{",
        b"{{{{",
        b"{{{{{{",
        b"|NsC1|NsC1",
        b"zzzz",
        b"~~~~~~~~~",
        b"~~~~~~~~~~",
    ]
    for index, text in enumerate(overflow_inputs):
        add("b85decode", text, f"b85decode_overflow_{index}", "errors")

    final_group_inputs = [
        b"0",
        b"00",
        b"000",
        b"0000",
        b"00000",
        b"000000",
        b"0000000",
        b"00000000",
        b"000000000",
        b"!",
        b"!!",
        b"!!!",
        b"!!!!",
        b"!!!!!",
        b"a",
        b"ab",
        b"abc",
        b"abcd",
        b"abcde",
    ]
    for index, text in enumerate(final_group_inputs):
        add("b85decode", text, f"b85decode_final_group_{index}", "base85")
    return cases


def _ascii85_cases() -> list[Case]:
    cases: list[Case] = []

    def add(op: str, data: bytes, label: str, category: str, **options: object) -> None:
        cases.append(
            Case(
                op=op,
                data=data,
                label=label,
                category=category,
                seed=20261238,
                index=len(cases),
                **options,
            )
        )

    for length in range(0, 17):
        raw = _seq(length)
        for foldspaces in (False, True):
            for pad in (False, True):
                for adobe in (False, True):
                    options = dict(foldspaces=foldspaces, pad=pad, adobe=adobe)
                    add(
                        "a85encode",
                        raw,
                        f"a85encode_len_{length}_{foldspaces}_{pad}_{adobe}",
                        "ascii85",
                        **options,
                    )
                    encoded = base64.a85encode(raw, **options)
                    add(
                        "a85decode",
                        encoded,
                        f"a85decode_len_{length}_{foldspaces}_{pad}_{adobe}",
                        "ascii85",
                        foldspaces=foldspaces,
                        adobe=adobe,
                    )

    wrap_payloads = [b"", b"abc", b"www.python.org", _seq(57), _seq(114)]
    for wrapcol in [1, 2, 3, 5, 7, 10, 20, 76, -1, -2, -5]:
        for adobe in (False, True):
            for payload_index, raw in enumerate(wrap_payloads):
                add(
                    "a85encode",
                    raw,
                    f"a85encode_wrap_{wrapcol}_{adobe}_{payload_index}",
                    "ascii85",
                    wrapcol=wrapcol,
                    adobe=adobe,
                )
                encoded = base64.a85encode(raw, wrapcol=wrapcol, adobe=adobe)
                add(
                    "a85decode",
                    encoded,
                    f"a85decode_wrap_{wrapcol}_{adobe}_{payload_index}",
                    "ascii85",
                    adobe=adobe,
                )

    for length in range(1, 9):
        raw = b"\x00" * length
        for pad in (False, True):
            for adobe in (False, True):
                add(
                    "a85encode",
                    raw,
                    f"a85encode_zero_{length}_{pad}_{adobe}",
                    "ascii85",
                    pad=pad,
                    adobe=adobe,
                )
        spaces = b" " * length
        for foldspaces in (False, True):
            add(
                "a85encode",
                spaces,
                f"a85encode_spaces_{length}_{foldspaces}",
                "ascii85",
                foldspaces=foldspaces,
            )

    decode_specials = [
        (b"", {}),
        (b"z", {}),
        (b"z!!!!", {}),
        (b"zz", {}),
        (b"y", {"foldspaces": True}),
        (b"y+9", {"foldspaces": True}),
        (b"a z bc", {}),
        (b"aaaay", {"foldspaces": True}),
        (b"s", {}),
        (b"s8W-!", {}),
        (b"rr", {}),
        (b"u", {}),
        (b"uuuu", {}),
        (b"uuuuu", {}),
        (b"uuuuuu", {}),
        (b"abcx", {}),
        (b"~", {}),
        (b"\x00", {}),
        (b"\xff", {}),
        (b"a b\nc\td\re\vf\x0cg", {}),
        (b"a b\nc", {"ignorechars": b""}),
        (b"a b\nc", {"ignorechars": b" \n"}),
        (b"a b\nc", {"ignorechars": b" \t\n\r\v\f"}),
        (b"y", {"foldspaces": False}),
        (b"y", {"foldspaces": True, "ignorechars": b"y"}),
        (b"z", {"ignorechars": b"z"}),
        (b"!z", {}),
        (b"z!", {}),
    ]
    for index, (text, options) in enumerate(decode_specials):
        add(
            "a85decode",
            text,
            f"a85decode_special_{index}",
            "ascii85"
            if "ignorechars" not in options or options["ignorechars"] != b""
            else "errors",
            **options,
        )

    adobe_specials = [
        (b"<~!!!!~>", {}),
        (b"<~~>", {}),
        (b"<~z~>", {}),
        (b"<~y~>", {"foldspaces": True}),
        (b"~>", {}),
        (b"<~", {}),
        (b"<~~", {}),
        (b"<~!!!!", {}),
        (b"!!!!~>", {}),
        (b"<~!!!!~>~>", {}),
        (b"<~<~!!!!~>~>", {}),
        (b"<~!!!!~~>", {}),
    ]
    for index, (text, extra) in enumerate(adobe_specials):
        options = dict(adobe=True)
        options.update(extra)
        add(
            "a85decode",
            text,
            f"a85decode_adobe_{index}",
            "ascii85",
            **options,
        )

    rng = random.Random(20261239)
    for index in range(40):
        length = rng.choice([0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128])
        raw = _rand_bytes(rng, length)
        foldspaces = bool(rng.randrange(2))
        pad = bool(rng.randrange(2))
        adobe = bool(rng.randrange(2))
        wrapcol = rng.choice([0, 0, 0, 1, 5, 10, 20, -1])
        add(
            "a85encode",
            raw,
            f"a85encode_random_{index}",
            "ascii85",
            foldspaces=foldspaces,
            wrapcol=wrapcol,
            pad=pad,
            adobe=adobe,
        )
        encoded = base64.a85encode(
            raw,
            foldspaces=foldspaces,
            wrapcol=wrapcol,
            pad=pad,
            adobe=adobe,
        )
        add(
            "a85decode",
            encoded,
            f"a85decode_random_{index}",
            "ascii85",
            foldspaces=foldspaces,
            adobe=adobe,
        )

    for length in [127, 128, 255, 256, 512, 1024, 4096]:
        raw = _pattern(length)
        category = "ascii85" if length <= 256 else "boundaries"
        encoded = base64.a85encode(raw, wrapcol=76, adobe=True)
        add(
            "a85encode",
            raw,
            f"a85encode_large_{length}",
            category,
            wrapcol=76,
            adobe=True,
        )
        add(
            "a85decode",
            encoded,
            f"a85decode_large_{length}",
            category,
            adobe=True,
        )
    return cases


def golden_cases() -> list[Case]:
    cases: list[Case] = []
    cases.extend(_base16_cases())
    cases.extend(_base32_cases())
    cases.extend(_base64_cases())
    cases.extend(_multiline_cases())
    cases.extend(_base85_cases())
    cases.extend(_ascii85_cases())
    return cases
