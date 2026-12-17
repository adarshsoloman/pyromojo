"""Deterministic seeded generators for Stage 3 differential campaigns."""

from __future__ import annotations

import base64
import random
from collections.abc import Callable

from .serialization import Case

FAMILIES = ("base16", "base32", "base64", "multiline", "base85", "ascii85")

VALID_SEEDS = {
    "base16": 20261241,
    "base32": 20261242,
    "base64": 20261243,
    "base85": 20261244,
    "ascii85": 20261245,
    "multiline": 20261246,
}

MALFORMED_SEEDS = {
    "base16": 20261251,
    "base32": 20261252,
    "base64": 20261253,
    "multiline": 20261254,
    "base85": 20261255,
    "ascii85": 20261256,
}

_TINY_LENGTHS = list(range(0, 17))


def _length(rng: random.Random, max_length: int = 2048) -> int:
    upper = min(max_length, 2048)
    bucket = rng.randrange(100)
    if bucket < 30:
        return rng.randrange(0, min(9, upper + 1))
    if bucket < 60:
        return rng.randrange(0, min(33, upper + 1))
    if bucket < 85:
        return rng.randrange(0, min(129, upper + 1))
    if bucket < 97:
        return rng.randrange(0, min(513, upper + 1))
    if upper <= 513:
        return upper
    return rng.randrange(513, upper + 1)


def _data(rng: random.Random, max_length: int = 2048) -> bytes:
    length = _length(rng, max_length)
    mode = rng.randrange(10)
    if mode == 0:
        return b"\x00" * length
    if mode == 1:
        return b"\xff" * length
    if mode == 2:
        return bytes(index % 256 for index in range(length))
    if mode == 3:
        value = rng.randrange(256)
        return bytes([value]) * length
    if mode == 4:
        pattern = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 5)))
        return (pattern * ((length // len(pattern)) + 1))[:length]
    return bytes(rng.getrandbits(8) for _ in range(length))


def _random_bytes(rng: random.Random, max_length: int = 64) -> bytes:
    length = rng.choice(_TINY_LENGTHS) if rng.randrange(2) else rng.randrange(0, max_length)
    return bytes(rng.getrandbits(8) for _ in range(length))


def _mutate(
    data: bytes,
    rng: random.Random,
    pool: bytes,
    *,
    whitespace: bytes = b" \n\t\r\v\f",
    allow_bit_flip: bool = True,
) -> bytes:
    out = bytearray(data)
    operations = rng.randrange(1, 4)
    for _ in range(operations):
        kind = rng.randrange(10)
        if not out and kind in (0, 1, 3, 4, 6):
            out.append(rng.choice(pool))
            continue
        if kind == 0 and allow_bit_flip:
            position = rng.randrange(len(out))
            out[position] ^= 1 << rng.randrange(8)
        elif kind == 1:
            out[rng.randrange(len(out))] = rng.choice(pool)
        elif kind == 2:
            out.insert(rng.randrange(len(out) + 1), rng.choice(pool))
        elif kind == 3:
            start = rng.randrange(len(out))
            count = rng.randrange(1, min(4, len(out) - start) + 1)
            del out[start : start + count]
        elif kind == 4:
            out = out[: rng.randrange(len(out) + 1)]
        elif kind == 5:
            out.insert(rng.randrange(len(out) + 1), rng.choice(whitespace))
        elif kind == 6:
            start = rng.randrange(len(out))
            end = min(len(out), start + rng.randrange(1, 5))
            out.extend(out[start:end])
        elif kind == 7:
            out.extend(rng.choice(pool) for _ in range(rng.randrange(1, 4)))
        elif kind == 8:
            out.insert(0, rng.choice(pool))
        else:
            out = bytearray(_random_bytes(rng, 48))
    return bytes(out)


def _case(
    op: str,
    data: bytes,
    seed: int,
    index: int,
    category: str,
    **options: object,
) -> Case:
    return Case(
        op=op,
        data=data,
        label=f"{category}_{seed}_{index}",
        category=category,
        seed=seed,
        index=index,
        **options,
    )


def _valid_base16(rng: random.Random, seed: int, index: int) -> Case:
    if index % 2 == 0:
        return _case("b16encode", _data(rng), seed, index, "random_base16_valid")
    encoded = base64.b16encode(_data(rng))
    casefold = False
    if rng.randrange(4) == 0:
        encoded = encoded.lower()
        casefold = True
    elif rng.randrange(5) == 0:
        chars = bytearray(encoded)
        for position in range(len(chars)):
            if 65 <= chars[position] <= 70 and rng.randrange(2):
                chars[position] += 32
        encoded = bytes(chars)
        casefold = True
    return _case(
        "b16decode",
        encoded,
        seed,
        index,
        "random_base16_valid",
        casefold=casefold,
    )


def _valid_base32(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base32_valid"
    choice = index % 4
    if choice == 0:
        return _case("b32encode", _data(rng), seed, index, category)
    if choice == 1:
        return _case("b32hexencode", _data(rng), seed, index, category)
    raw = _data(rng)
    if choice == 2:
        encoded = base64.b32encode(raw)
        map01 = rng.choice([None, None, None, b"I", b"L"])
        if map01 is not None:
            encoded = encoded.replace(map01, b"1")
            if rng.randrange(2):
                encoded = encoded.replace(b"O", b"0")
        casefold = bool(rng.randrange(2))
        if casefold and rng.randrange(2):
            encoded = encoded.lower()
        return _case(
            "b32decode",
            encoded,
            seed,
            index,
            category,
            casefold=casefold,
            map01=map01,
        )
    encoded = base64.b32hexencode(raw)
    casefold = bool(rng.randrange(2))
    if casefold and rng.randrange(2):
        encoded = encoded.lower()
    return _case(
        "b32hexdecode",
        encoded,
        seed,
        index,
        category,
        casefold=casefold,
    )


_SAFE_B64_ALTCHARS = [b"*$", b"!?", b"ab", b"+/", b"++"]


def _valid_base64(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base64_valid"
    choice = index % 8
    raw = _data(rng)
    if choice == 0:
        return _case("b64encode", raw, seed, index, category)
    if choice == 1:
        return _case(
            "b64encode",
            raw,
            seed,
            index,
            category,
            altchars=rng.choice(_SAFE_B64_ALTCHARS),
        )
    if choice == 2:
        return _case(
            "b64decode",
            base64.b64encode(raw),
            seed,
            index,
            category,
            validate=bool(rng.randrange(2)),
        )
    if choice == 3:
        altchars = rng.choice(_SAFE_B64_ALTCHARS[:3])
        return _case(
            "b64decode",
            base64.b64encode(raw, altchars=altchars),
            seed,
            index,
            category,
            validate=bool(rng.randrange(2)),
            altchars=altchars,
        )
    if choice == 4:
        return _case("standard_b64encode", raw, seed, index, category)
    if choice == 5:
        return _case(
            "standard_b64decode",
            base64.standard_b64encode(raw),
            seed,
            index,
            category,
        )
    if choice == 6:
        return _case("urlsafe_b64encode", raw, seed, index, category)
    encoded = base64.urlsafe_b64encode(raw)
    if rng.randrange(3) == 0:
        encoded = encoded.replace(b"-", b"+").replace(b"_", b"/")
    return _case(
        "urlsafe_b64decode",
        encoded,
        seed,
        index,
        category,
    )


def _valid_multiline(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_multiline_valid"
    raw = _data(rng)
    if index % 2 == 0:
        return _case("encodebytes", raw, seed, index, category)
    encoded = base64.b64encode(raw) if rng.randrange(3) == 0 else base64.encodebytes(raw)
    return _case("decodebytes", encoded, seed, index, category)


def _valid_base85(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base85_valid"
    raw = _data(rng)
    pad = bool(rng.randrange(2))
    if index % 2 == 0:
        return _case("b85encode", raw, seed, index, category, pad=pad)
    return _case(
        "b85decode",
        base64.b85encode(raw, pad=pad),
        seed,
        index,
        category,
    )


def _valid_ascii85(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_ascii85_valid"
    foldspaces = bool(rng.randrange(2))
    wrapcol = rng.choice([0, 0, 0, 0, 1, 2, 3, 5, 7, 10, 20, 100, -1, -2, -5])
    pad = bool(rng.randrange(2))
    adobe = bool(rng.randrange(2))
    raw = _data(rng, 1024 if wrapcol in (1, 2, -1, -2) else 2048)
    if index % 2 == 0:
        return _case(
            "a85encode",
            raw,
            seed,
            index,
            category,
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
    ignorechars: bytes | None = None
    if rng.randrange(4) == 0:
        if b"\n" in encoded:
            ignorechars = rng.choice([b"\n", b" \n", b" \t\n\r\v"])
        else:
            ignorechars = rng.choice([b"", b" \n", b"\f \n\t", b"\x00\xff"])
    return _case(
        "a85decode",
        encoded,
        seed,
        index,
        category,
        foldspaces=foldspaces,
        adobe=adobe,
        ignorechars=ignorechars,
    )


_VALID_BUILDERS: dict[str, Callable[[random.Random, int, int], Case]] = {
    "base16": _valid_base16,
    "base32": _valid_base32,
    "base64": _valid_base64,
    "multiline": _valid_multiline,
    "base85": _valid_base85,
    "ascii85": _valid_ascii85,
}


def valid_cases(family: str, seed: int, count: int) -> list[Case]:
    if family not in _VALID_BUILDERS:
        raise ValueError(f"unknown family: {family!r}")
    rng = random.Random(seed)
    builder = _VALID_BUILDERS[family]
    return [builder(rng, seed, index) for index in range(count)]


def _malformed_base16(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base16_malformed"
    if rng.randrange(10) < 7:
        data = base64.b16encode(_data(rng, 512))
        if rng.randrange(4) == 0:
            data = data.lower()
        data = _mutate(
            data,
            rng,
            b"0123456789ABCDEFabcdefGZ! \n\t\x00\xff-",
        )
    else:
        data = _random_bytes(rng, 65)
    return _case(
        "b16decode",
        data,
        seed,
        index,
        category,
        casefold=bool(rng.randrange(2)),
    )


_B32_POOL = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567abcdefghijklmnopqrstuvwxyz0189=! \n\t\r\x00\xff"
_B32_MAP01_VARIANTS: list[bytes | None] = [
    None,
    None,
    b"I",
    b"L",
    b"=",
    b"",
    b"LL",
    b"0",
    b"1",
    b"\xff",
]


def _malformed_base32(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base32_malformed"
    if index % 2 == 0:
        op = "b32decode"
        encoded = base64.b32encode(_data(rng, 256))
        if rng.randrange(5) == 0:
            encoded = encoded.lower()
        data = _mutate(encoded, rng, _B32_POOL)
        map01 = rng.choice(_B32_MAP01_VARIANTS)
        casefold = bool(rng.randrange(2))
        return _case(
            op,
            data,
            seed,
            index,
            category,
            casefold=casefold,
            map01=map01,
        )
    op = "b32hexdecode"
    encoded = base64.b32hexencode(_data(rng, 256))
    if rng.randrange(5) == 0:
        encoded = encoded.lower()
    data = _mutate(encoded, rng, _B32_POOL)
    return _case(
        op,
        data,
        seed,
        index,
        category,
        casefold=bool(rng.randrange(2)),
    )


_B64_POOL = (
    b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=-_! \n\t\r\v\f\x00\x80\xff"
)
_B64_ALTCHARS_VARIANTS: list[bytes | None] = [
    None,
    None,
    b"*$",
    b"-_",
    b"+/",
    b"++",
    b"==",
    b"=*",
    b"*=",
    b"\x00\xff",
    b"",
    b"*",
    b"***",
]


def _malformed_base64(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base64_malformed"
    selector = index % 10
    if selector == 0:
        altchars = rng.choice(_B64_ALTCHARS_VARIANTS)
        return _case(
            "b64encode",
            _data(rng, 512),
            seed,
            index,
            category,
            altchars=altchars,
        )
    if selector == 1:
        raw = _data(rng, 256)
        encoded = base64.urlsafe_b64encode(raw)
        data = _mutate(encoded, rng, _B64_POOL)
        return _case("urlsafe_b64decode", data, seed, index, category)
    if selector == 2:
        raw = _data(rng, 256)
        encoded = base64.standard_b64encode(raw)
        data = _mutate(encoded, rng, _B64_POOL)
        return _case("standard_b64decode", data, seed, index, category)
    raw = _data(rng, 256)
    if rng.randrange(2):
        encoded = base64.b64encode(raw)
    else:
        safe_alt = rng.choice(_SAFE_B64_ALTCHARS[:3])
        encoded = base64.b64encode(raw, altchars=safe_alt)
    data = _mutate(encoded, rng, _B64_POOL)
    if rng.randrange(4) == 0:
        data = _random_bytes(rng, 48)
    altchars = rng.choice(_B64_ALTCHARS_VARIANTS)
    return _case(
        "b64decode",
        data,
        seed,
        index,
        category,
        validate=bool(rng.randrange(2)),
        altchars=altchars,
    )


def _malformed_multiline(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_multiline_malformed"
    raw = _data(rng, 512)
    if rng.randrange(3) == 0:
        encoded = base64.encodebytes(raw)
        data = _mutate(
            encoded,
            rng,
            _B64_POOL,
            whitespace=b" \n\t\r\v\f",
        )
    else:
        data = _random_bytes(rng, 128)
    return _case("decodebytes", data, seed, index, category)


_B85_POOL = (
    b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    b"!#$%&()*+-;<=>?@^_`{|}~\"'/\\[]:,. \n\t\r\x00\xff"
)


def _malformed_base85(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_base85_malformed"
    selector = index % 10
    if selector < 6:
        encoded = base64.b85encode(_data(rng, 256), pad=bool(rng.randrange(2)))
        data = _mutate(encoded, rng, _B85_POOL)
    elif selector < 8:
        high_chars = b"~}|{zyxwvutsrqponmlkjihgfedcba`_^]\\[ZYXWVUTSRQPONMLKJIHGFEDCBA@?>=<;:98765"
        length = rng.randrange(1, 10)
        data = bytes(rng.choice(high_chars) for _ in range(length))
    else:
        data = _random_bytes(rng, 48)
    return _case("b85decode", data, seed, index, category)


_A85_POOL = (
    b"!\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`"
    b"abcdefghijklmnopqrstuvwxyz{|}~<>\n\r\t\x00\xff"
)
_A85_IGNORECHARS = [
    None,
    None,
    b"",
    b" ",
    b"\n",
    b" \n",
    b"\t\r\v",
    b"\f",
    b"z",
    b"y",
    b"!u",
    b"\x00\xff",
]


def _malformed_ascii85(rng: random.Random, seed: int, index: int) -> Case:
    category = "random_ascii85_malformed"
    selector = index % 10
    foldspaces = bool(rng.randrange(2))
    adobe = bool(rng.randrange(2))
    ignorechars = rng.choice(_A85_IGNORECHARS)
    if selector < 6:
        encoded = base64.a85encode(
            _data(rng, 256),
            foldspaces=foldspaces,
            wrapcol=rng.choice([0, 0, 1, 5, 10]),
            pad=bool(rng.randrange(2)),
            adobe=adobe,
        )
        data = _mutate(encoded, rng, _A85_POOL)
    elif selector < 8:
        special = rng.choice(
            [
                b"z",
                b"z!!!!",
                b"a z bc",
                b"aaaay",
                b"y+9",
                b"s",
                b"s8W-!",
                b"uuuuu",
                b"~~~~~",
                b"<~!!!!~>",
                b"<~~>",
                b"<~",
                b"~>",
                b"rr",
                b"abcx",
            ]
        )
        data = _mutate(special, rng, _A85_POOL)
    else:
        data = _random_bytes(rng, 48)
    return _case(
        "a85decode",
        data,
        seed,
        index,
        category,
        foldspaces=foldspaces,
        adobe=adobe,
        ignorechars=ignorechars,
    )


_MALFORMED_BUILDERS: dict[str, Callable[[random.Random, int, int], Case]] = {
    "base16": _malformed_base16,
    "base32": _malformed_base32,
    "base64": _malformed_base64,
    "multiline": _malformed_multiline,
    "base85": _malformed_base85,
    "ascii85": _malformed_ascii85,
}


def malformed_cases(family: str, seed: int, count: int) -> list[Case]:
    if family not in _MALFORMED_BUILDERS:
        raise ValueError(f"unknown family: {family!r}")
    rng = random.Random(seed)
    builder = _MALFORMED_BUILDERS[family]
    return [builder(rng, seed, index) for index in range(count)]


BOUNDARY_LENGTHS = [
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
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
    74,
    75,
    76,
    77,
    78,
    113,
    114,
    115,
    116,
    127,
    128,
    255,
    256,
    511,
    512,
    513,
    1024,
    4096,
]


def _boundary_data(length: int) -> bytes:
    return bytes((index * 37 + 11) % 256 for index in range(length))


def boundary_cases(seed: int = 20261260) -> list[Case]:
    cases: list[Case] = []
    for length in BOUNDARY_LENGTHS:
        raw = _boundary_data(length)
        specs: list[tuple[str, bytes, dict[str, object]]] = [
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
        for op, data, options in specs:
            cases.append(
                Case(
                    op=op,
                    data=data,
                    label=f"boundary_{length}_{op}",
                    category="boundaries",
                    seed=seed,
                    index=len(cases),
                    **options,
                )
            )
    return cases
