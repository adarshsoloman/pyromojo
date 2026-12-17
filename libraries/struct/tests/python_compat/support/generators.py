"""Deterministic golden and seeded randomized case generators for struct."""

from __future__ import annotations

import random
import struct as py_struct
from typing import Any

from .format_spec import expected_size, parse_fields
from .serialization import (
    Case,
    bool_value,
    bytes_value,
    float_bits,
    int_value,
    uint_value,
)

GOLDEN_SEED = 20261230
SEED_INTEGER = 20261231
SEED_FLOAT = 20261232
SEED_BOOL = 20261233
SEED_STRING = 20261234
SEED_MIXED = 20261235
SEED_FORMAT = 20261236
SEED_OFFSET = 20261237
SEED_RECORDS = 20261238
SEED_ERROR = 20261239

SIGNED_CODES = "bhilq"
UNSIGNED_CODES = "BHILQ"
FLOAT_CODES = "efd"
INT_CODES = SIGNED_CODES + UNSIGNED_CODES

SIGNED_RANGES = {
    "b": (-128, 127),
    "h": (-32768, 32767),
    "i": (-2147483648, 2147483647),
    "l": (-2147483648, 2147483647),
    "q": (-(1 << 63), (1 << 63) - 1),
}
UNSIGNED_RANGES = {
    "B": (0, 255),
    "H": (0, 65535),
    "I": (0, 4294967295),
    "L": (0, 4294967295),
    "Q": (0, (1 << 64) - 1),
}
CODE_WIDTHS = {
    "b": 1,
    "B": 1,
    "?": 1,
    "c": 1,
    "x": 1,
    "h": 2,
    "H": 2,
    "e": 2,
    "i": 4,
    "I": 4,
    "l": 4,
    "L": 4,
    "f": 4,
    "q": 8,
    "Q": 8,
    "d": 8,
    "s": 1,
    "p": 1,
}


def _case(
    label: str,
    category: str,
    op: str,
    format_string: str,
    values: list[dict[str, Any]] | None = None,
    buffer: bytes = b"",
    offset: int = 0,
    deviation: str = "",
    notes: str = "",
) -> Case:
    return Case(
        op=op,
        format=format_string,
        values=values or [],
        buffer=buffer,
        offset=offset,
        label=label,
        category=category,
        seed=GOLDEN_SEED,
        deviation=deviation,
        notes=notes,
    )


def _float_bits_from_value(value: float) -> dict[str, Any]:
    return {"kind": "float", "bits": py_struct.pack(">d", value).hex()}


def _bytes_of(pattern: int, count: int) -> bytes:
    return bytes([pattern & 0xFF]) * count


def _random_float_bits(rng: random.Random) -> str:
    choice = rng.randrange(8)
    if choice == 0:
        return rng.choice(
            [
                "0000000000000000",
                "8000000000000000",
                "7ff0000000000000",
                "fff0000000000000",
                "7ff8000000000000",
                "fff8000000000000",
                "7ff0000000000001",
            ]
        )
    if choice == 1:
        return py_struct.pack(
            ">d", rng.choice([0.0, -0.0, 1.0, -1.0, 0.5, -0.5, 0.1, 1.0 / 3.0])
        ).hex()
    if choice == 2:
        boundary = rng.choice(
            [
                65504.0,
                65519.0,
                65519.99609375,
                65520.0,
                3.4028235e38,
                3.4028235677973366e38,
                1e39,
                5.960464477539063e-08,
                2.9802322387695312e-08,
            ]
        )
        return py_struct.pack(">d", boundary).hex()
    while True:
        bits = rng.getrandbits(64)
        value = py_struct.unpack(">d", bits.to_bytes(8, "big"))[0]
        if value == value and abs(value) != float("inf"):
            return f"{bits:016x}"


def _random_signed(code: str, rng: random.Random) -> int:
    minimum, maximum = SIGNED_RANGES[code]
    choices = [minimum, maximum, 0, 1, -1, minimum + 1, maximum - 1]
    choices = [value for value in choices if minimum <= value <= maximum]
    if rng.random() < 0.55:
        return rng.choice(choices)
    return rng.randint(minimum, maximum)


def _random_unsigned(code: str, rng: random.Random) -> int:
    _, maximum = UNSIGNED_RANGES[code]
    choices = [0, 1, maximum, maximum - 1, min(maximum, 127), min(maximum, 128)]
    if rng.random() < 0.55:
        return rng.choice(choices)
    return rng.randint(0, maximum)


def golden_cases() -> list[Case]:
    """Build the reviewed deterministic golden-vector corpus."""
    cases: list[Case] = []
    add = cases.append

    # 1. Integer encoding
    add(_case("int b min", "integer", "pack", ">b", [int_value(-128)]))
    add(_case("int b max", "integer", "pack", ">b", [int_value(127)]))
    add(_case("int B min", "integer", "pack", ">B", [uint_value(0)]))
    add(_case("int B max", "integer", "pack", ">B", [uint_value(255)]))
    add(_case("int h min little", "integer", "pack", "<h", [int_value(-32768)]))
    add(_case("int h max big", "integer", "pack", ">h", [int_value(32767)]))
    add(_case("int H max", "integer", "pack", ">H", [uint_value(65535)]))
    add(_case("int i min little", "integer", "pack", "<i", [int_value(-2147483648)]))
    add(_case("int I max big", "integer", "pack", ">I", [uint_value(4294967295)]))
    add(_case("int l standard width", "integer", "pack", ">l", [int_value(-2147483648)]))
    add(_case("int L standard width", "integer", "pack", ">L", [uint_value(4294967295)]))
    add(_case("int q min", "integer", "pack", ">q", [int_value(-(1 << 63))]))
    add(_case("int Q max", "integer", "pack", ">Q", [uint_value((1 << 64) - 1)]))
    add(
        _case(
            "int mixed boundaries big",
            "integer",
            "pack",
            ">bBhHiIlLqQ",
            [
                int_value(-128),
                uint_value(255),
                int_value(-32768),
                uint_value(65535),
                int_value(-2147483648),
                uint_value(4294967295),
                int_value(-2147483648),
                uint_value(4294967295),
                int_value(-(1 << 63)),
                uint_value((1 << 64) - 1),
            ],
        )
    )
    add(
        _case(
            "int unpack signed unsigned big",
            "integer",
            "unpack",
            ">bBhH",
            buffer=bytes.fromhex("80ff8000ffff"),
        )
    )
    add(
        _case(
            "int unpack little order",
            "integer",
            "unpack",
            "<iH",
            buffer=bytes.fromhex("78563412cdab"),
        )
    )
    add(_case("int network prefix", "integer", "pack", "!h", [int_value(-2)]))
    add(_case("int native-equals prefix", "integer", "pack", "=h", [int_value(0x1234)]))
    add(_case("int leading zero count", "integer", "pack", ">02h", [int_value(1), int_value(2)]))

    # 2. Floating-point encoding
    add(_case("float e zero", "float", "pack", ">e", [_float_bits_from_value(0.0)]))
    add(_case("float e neg zero", "float", "pack", ">e", [_float_bits_from_value(-0.0)]))
    add(_case("float e one", "float", "pack", ">e", [_float_bits_from_value(1.0)]))
    add(_case("float e neg one", "float", "pack", "<e", [_float_bits_from_value(-1.0)]))
    add(_case("float e 0.1", "float", "pack", ">e", [_float_bits_from_value(0.1)]))
    add(
        _case(
            "float e one third",
            "float",
            "pack",
            ">e",
            [_float_bits_from_value(1.0 / 3.0)],
        )
    )
    add(
        _case(
            "float e smallest half subnormal",
            "float",
            "pack",
            ">e",
            [_float_bits_from_value(2.0**-24)],
        )
    )
    add(
        _case(
            "float e below half subnormal",
            "float",
            "pack",
            ">e",
            [_float_bits_from_value(2.0**-25)],
        )
    )
    add(_case("float e max finite", "float", "pack", ">e", [_float_bits_from_value(65504.0)]))
    add(_case("float e boundary 65519", "float", "pack", ">e", [_float_bits_from_value(65519.0)]))
    add(
        _case(
            "float e boundary below 65520",
            "float",
            "pack",
            ">e",
            [_float_bits_from_value(65519.99609375)],
        )
    )
    add(_case("float e inf", "float", "pack", ">e", [float_bits("7ff0000000000000")]))
    add(_case("float e neg inf", "float", "pack", ">e", [float_bits("fff0000000000000")]))
    add(_case("float e nan", "float", "pack", ">e", [float_bits("7ff8000000000000")]))
    add(_case("float f zero", "float", "pack", ">f", [_float_bits_from_value(0.0)]))
    add(_case("float f neg zero", "float", "pack", ">f", [_float_bits_from_value(-0.0)]))
    add(_case("float f one", "float", "pack", ">f", [_float_bits_from_value(1.0)]))
    add(_case("float f 0.1", "float", "pack", ">f", [_float_bits_from_value(0.1)]))
    add(
        _case(
            "float f one third",
            "float",
            "pack",
            ">f",
            [_float_bits_from_value(1.0 / 3.0)],
        )
    )
    add(
        _case(
            "float f min normal",
            "float",
            "pack",
            ">f",
            [_float_bits_from_value(1.1754943508222875e-38)],
        )
    )
    add(
        _case(
            "float f min subnormal",
            "float",
            "pack",
            ">f",
            [_float_bits_from_value(1.401298464324817e-45)],
        )
    )
    add(
        _case(
            "float f max finite",
            "float",
            "pack",
            ">f",
            [_float_bits_from_value(3.4028235e38)],
        )
    )
    add(_case("float f inf", "float", "pack", ">f", [float_bits("7ff0000000000000")]))
    add(_case("float f nan", "float", "pack", ">f", [float_bits("7ff8000000000000")]))
    add(_case("float d zero", "float", "pack", ">d", [_float_bits_from_value(0.0)]))
    add(_case("float d neg zero", "float", "pack", ">d", [_float_bits_from_value(-0.0)]))
    add(_case("float d 1.5", "float", "pack", ">d", [_float_bits_from_value(1.5)]))
    add(_case("float d -1.5 little", "float", "pack", "<d", [_float_bits_from_value(-1.5)]))
    add(_case("float d 0.1", "float", "pack", ">d", [_float_bits_from_value(0.1)]))
    add(
        _case(
            "float d one third",
            "float",
            "pack",
            ">d",
            [_float_bits_from_value(1.0 / 3.0)],
        )
    )
    add(
        _case(
            "float d min subnormal",
            "float",
            "pack",
            ">d",
            [_float_bits_from_value(5e-324)],
        )
    )
    add(
        _case(
            "float d max finite",
            "float",
            "pack",
            ">d",
            [_float_bits_from_value(1.7976931348623157e308)],
        )
    )
    add(_case("float d inf", "float", "pack", ">d", [float_bits("7ff0000000000000")]))
    add(_case("float d nan", "float", "pack", ">d", [float_bits("7ff8000000000000")]))
    add(_case("float unpack half one", "float", "unpack", ">e", buffer=bytes.fromhex("3c00")))
    add(_case("float unpack half subnormal", "float", "unpack", ">e", buffer=bytes.fromhex("0001")))
    add(_case("float unpack half inf", "float", "unpack", ">e", buffer=bytes.fromhex("7c00")))
    add(_case("float unpack half neg inf", "float", "unpack", ">e", buffer=bytes.fromhex("fc00")))
    add(_case("float unpack half nan", "float", "unpack", ">e", buffer=bytes.fromhex("7e00")))
    add(
        _case(
            "float unpack half payload nan", "float", "unpack", ">e", buffer=bytes.fromhex("7c01")
        )
    )
    add(
        _case(
            "float unpack half negative nan", "float", "unpack", ">e", buffer=bytes.fromhex("fe00")
        )
    )
    add(_case("float unpack single one", "float", "unpack", ">f", buffer=bytes.fromhex("3f800000")))
    add(_case("float unpack single nan", "float", "unpack", ">f", buffer=bytes.fromhex("7fc00001")))
    add(
        _case(
            "float unpack double one little",
            "float",
            "unpack",
            "<d",
            buffer=bytes.fromhex("000000000000f83f"),
        )
    )
    add(
        _case(
            "float unpack double neg zero",
            "float",
            "unpack",
            ">d",
            buffer=bytes.fromhex("8000000000000000"),
        )
    )

    # 3. Boolean encoding
    add(_case("bool true", "bool", "pack", ">?", [bool_value(True)]))
    add(_case("bool false", "bool", "pack", ">?", [bool_value(False)]))
    add(
        _case(
            "bool repeated pack",
            "bool",
            "pack",
            ">3?",
            [bool_value(True), bool_value(False), bool_value(True)],
        )
    )
    add(_case("bool unpack labels", "bool", "unpack", ">3?", buffer=bytes.fromhex("0200ff")))
    add(_case("bool unpack one zero", "bool", "unpack", "<?", buffer=bytes.fromhex("00")))

    # 4. Strings and Pascal strings and chars
    add(_case("s pack zero length", "string", "pack", ">0s", [bytes_value(b"abc")]))
    add(_case("s pack short pads", "string", "pack", ">4s", [bytes_value(b"ab")]))
    add(_case("s pack long truncates", "string", "pack", ">2s", [bytes_value(b"abcd")]))
    add(_case("s pack empty field", "string", "pack", ">4s", [bytes_value(b"")]))
    add(_case("s unpack full field", "string", "unpack", ">4s", buffer=bytes.fromhex("61620000")))
    add(_case("s unpack zero length", "string", "unpack", ">0s"))
    add(_case("s unpack non-ascii", "string", "unpack", ">3s", buffer=bytes.fromhex("ff00aa")))
    add(_case("p pack count zero", "string", "pack", ">0p", [bytes_value(b"ab")]))
    add(_case("p pack default count", "string", "pack", ">p", [bytes_value(b"ab")]))
    add(_case("p pack count two", "string", "pack", ">2p", [bytes_value(b"ab")]))
    add(_case("p pack count five", "string", "pack", ">5p", [bytes_value(b"ab")]))
    add(_case("p pack count 255", "string", "pack", ">255p", [bytes_value(_bytes_of(0x61, 255))]))
    add(_case("p pack count 256", "string", "pack", ">256p", [bytes_value(_bytes_of(0x62, 300))]))
    add(_case("p pack count 300", "string", "pack", ">300p", [bytes_value(b"ab")]))
    add(
        _case(
            "p pack count 300 content clamp",
            "string",
            "pack",
            ">300p",
            [bytes_value(_bytes_of(0x63, 300))],
        )
    )
    add(_case("p unpack default", "string", "unpack", ">p", buffer=bytes.fromhex("00")))
    add(_case("p unpack count two", "string", "unpack", ">2p", buffer=bytes.fromhex("0161")))
    add(_case("p unpack clamp ff", "string", "unpack", ">5p", buffer=bytes.fromhex("ff61626364")))
    add(
        _case(
            "p unpack length byte five",
            "string",
            "unpack",
            ">5p",
            buffer=bytes.fromhex("0561626364"),
        )
    )
    add(_case("c pack single", "string", "pack", ">c", [bytes_value(b"A")]))
    add(
        _case(
            "c pack three",
            "string",
            "pack",
            ">3c",
            [bytes_value(b"A"), bytes_value(b"B"), bytes_value(b"C")],
        )
    )
    add(_case("c unpack three", "string", "unpack", ">3c", buffer=bytes.fromhex("414243")))
    add(_case("c unpack high byte", "string", "unpack", "<c", buffer=bytes.fromhex("ff")))

    # 5. Padding and whitespace
    add(_case("pad three zeros", "padding", "pack", ">3x"))
    add(_case("pad between ints", "padding", "pack", ">i3xi", [int_value(1), int_value(2)]))
    add(_case("pad zero count", "padding", "pack", ">0x"))
    add(_case("pad unpack consumed", "padding", "unpack", ">3x", buffer=bytes.fromhex("000000")))
    add(
        _case(
            "pad pack_into zeroes destination",
            "padding",
            "pack_into",
            ">2x",
            buffer=bytes.fromhex("aaaaaaaa"),
            offset=0,
        )
    )
    add(_case("repeated zero count int", "padding", "pack", ">0i"))

    # 6. Parsing and layout
    add(_case("calc empty format", "parsing", "calcsize", ""))
    add(_case("calc whitespace format", "parsing", "calcsize", "   "))
    add(_case("calc prefix only", "parsing", "calcsize", ">"))
    add(_case("calc whitespace between", "parsing", "calcsize", "> i"))
    add(_case("calc trailing whitespace", "parsing", "calcsize", ">i  "))
    add(_case("calc tab whitespace", "parsing", "calcsize", ">\ti"))
    add(_case("calc all standard codes", "parsing", "calcsize", ">xcbB?hHiIlLqQefdsp"))
    add(_case("calc little mixed", "parsing", "calcsize", "<bh"))
    add(_case("calc zero repeated l", "parsing", "calcsize", "<llh0l"))
    add(_case("calc native byte order standard size", "parsing", "calcsize", "=llh0l"))
    add(_case("calc large string size", "parsing", "calcsize", ">100000000000s"))
    add(_case("calc allocation boundary size", "parsing", "calcsize", ">2000000000s"))
    add(_case("calc format info mixed", "parsing", "format_info", "<b3xH2s"))
    add(_case("format info single int", "parsing", "format_info", ">i"))
    add(_case("format info empty", "parsing", "format_info", ""))
    add(_case("format info whitespace items", "parsing", "format_info", ">i i"))
    add(_case("format info leading zero count", "parsing", "format_info", ">02h"))
    add(_case("format info chars", "parsing", "format_info", ">3c"))
    add(_case("format info pascal", "parsing", "format_info", ">5p"))
    add(
        _case(
            "format pack matches module pack",
            "parsing",
            "format_pack",
            "<h3s",
            [int_value(-2), bytes_value(b"abc")],
        )
    )
    add(_case("format pack unsigned byte", "parsing", "format_pack", ">B", [uint_value(7)]))

    # 7. Repeated fields
    add(
        _case(
            "repeat three ints",
            "repeated",
            "pack",
            ">3i",
            [int_value(1), int_value(2), int_value(3)],
        )
    )
    add(
        _case(
            "repeat unpack ints",
            "repeated",
            "unpack",
            ">3i",
            buffer=bytes.fromhex("000000010000000200000003"),
        )
    )
    add(
        _case(
            "repeat shorts and bytes",
            "repeated",
            "pack",
            "<2h4B",
            [
                int_value(-1),
                int_value(2),
                uint_value(3),
                uint_value(4),
                uint_value(5),
                uint_value(6),
            ],
        )
    )
    add(_case("repeat bool", "repeated", "pack", ">2?", [bool_value(True), bool_value(False)]))
    add(
        _case(
            "repeat halves",
            "repeated",
            "pack",
            ">2e",
            [_float_bits_from_value(1.0), _float_bits_from_value(0.5)],
        )
    )
    add(
        _case(
            "repeat chars",
            "repeated",
            "pack",
            ">3c",
            [bytes_value(b"a"), bytes_value(b"b"), bytes_value(b"c")],
        )
    )
    add(
        _case(
            "repeat mixed ints",
            "repeated",
            "pack",
            ">2h4B",
            [
                int_value(-2),
                int_value(2),
                uint_value(1),
                uint_value(2),
                uint_value(3),
                uint_value(4),
            ],
        )
    )
    add(_case("repeat zero count unpack", "repeated", "unpack", ">0i"))
    add(_case("repeat zero char unpack", "repeated", "unpack", ">0c"))
    add(_case("repeat long string", "repeated", "pack", ">3s", [bytes_value(b"abcdef")]))
    add(
        _case(
            "repeat mixed unpack",
            "repeated",
            "unpack",
            ">2h4B",
            buffer=bytes.fromhex("fffe000201020304"),
        )
    )
    add(_case("repeat nonzero whitespace format", "repeated", "calcsize", ">3i 2h"))

    # 8. Offsets
    buffer8 = bytes.fromhex("0001020304050607")
    add(_case("unpack_from offset zero", "offsets", "unpack_from", ">i", buffer=buffer8, offset=0))
    add(_case("unpack_from offset two", "offsets", "unpack_from", ">i", buffer=buffer8, offset=2))
    add(
        _case(
            "unpack_from offset exact end", "offsets", "unpack_from", ">i", buffer=buffer8, offset=4
        )
    )
    add(
        _case(
            "unpack_from extra trailing", "offsets", "unpack_from", "<h", buffer=buffer8, offset=5
        )
    )
    dest8 = _bytes_of(0xAA, 8)
    add(
        _case(
            "pack_into offset zero",
            "offsets",
            "pack_into",
            ">i",
            buffer=dest8,
            offset=0,
            values=[int_value(0x01020304)],
        )
    )
    add(
        _case(
            "pack_into offset four",
            "offsets",
            "pack_into",
            ">i",
            buffer=dest8,
            offset=4,
            values=[int_value(0x01020304)],
        )
    )
    add(
        _case(
            "pack_into offset two short",
            "offsets",
            "pack_into",
            "<h",
            buffer=_bytes_of(0x55, 4),
            offset=2,
            values=[int_value(-2)],
        )
    )
    add(
        _case(
            "format pack_into offset",
            "offsets",
            "format_pack_into",
            ">h",
            buffer=_bytes_of(0x11, 6),
            offset=3,
            values=[int_value(0x1234)],
        )
    )
    add(
        _case(
            "format unpack_from offset",
            "offsets",
            "format_unpack_from",
            ">h",
            buffer=bytes.fromhex("0000112200"),
            offset=2,
        )
    )

    # 9. Buffer operations
    add(
        _case("unpack exact size", "buffers", "unpack", ">hI", buffer=bytes.fromhex("123456789abc"))
    )
    add(_case("unpack empty format empty buffer", "buffers", "unpack", ""))
    add(_case("unpack zero string empty", "buffers", "unpack", ">0s"))
    add(_case("unpack_format empty", "buffers", "format_unpack", ""))
    add(
        _case(
            "unpack_format short string",
            "buffers",
            "format_unpack",
            ">2s",
            buffer=bytes.fromhex("6162"),
        )
    )
    add(_case("unpack_extra_data", "buffers", "unpack", ">h", buffer=bytes.fromhex("000100")))
    add(_case("unpack_short_data", "buffers", "unpack", ">i", buffer=bytes.fromhex("000000")))
    add(_case("unpack_long_data", "buffers", "unpack", ">i", buffer=bytes.fromhex("0000000000")))
    add(
        _case(
            "unpack_too_many_values_for_trailing",
            "buffers",
            "unpack_from",
            ">h",
            buffer=bytes.fromhex("00010203"),
            offset=0,
        )
    )
    add(
        _case(
            "buffer_pack_into_overwrite_middle",
            "buffers",
            "pack_into",
            "<h",
            buffer=_bytes_of(0xCC, 5),
            offset=1,
            values=[int_value(0x1234)],
        )
    )

    # 10. Iteration
    add(
        _case(
            "iter two records",
            "iteration",
            "iter_unpack",
            ">h",
            buffer=bytes.fromhex("000100020003"),
        )
    )
    add(_case("iter empty buffer", "iteration", "iter_unpack", ">h"))
    add(
        _case(
            "iter two int records",
            "iteration",
            "format_iter_unpack",
            "<i",
            buffer=bytes.fromhex("01000000feffffff"),
        )
    )
    add(
        _case(
            "iter string records",
            "iteration",
            "iter_unpack",
            ">4s",
            buffer=bytes.fromhex("6162636465666768"),
        )
    )
    add(
        _case(
            "iter mixed records",
            "iteration",
            "iter_unpack",
            ">b?",
            buffer=bytes.fromhex("01010200"),
        )
    )
    add(_case("iter_zero_size_error", "iteration", "iter_unpack", ">0s"))
    add(
        _case(
            "iter_nonmultiple_error",
            "iteration",
            "iter_unpack",
            ">i",
            buffer=bytes.fromhex("000102"),
        )
    )
    add(_case("iter_format_empty_error", "iteration", "format_iter_unpack", ""))

    # 11. Error conditions
    add(_case("error b above max", "errors", "pack", ">b", [int_value(128)]))
    add(_case("error b below min", "errors", "pack", ">b", [int_value(-129)]))
    add(_case("error B above max", "errors", "pack", ">B", [uint_value(256)]))
    add(_case("error h above max", "errors", "pack", ">h", [int_value(32768)]))
    add(_case("error H above max", "errors", "pack", ">H", [uint_value(65536)]))
    add(_case("error i above max", "errors", "pack", ">i", [int_value(2147483648)]))
    add(_case("error I above max", "errors", "pack", ">I", [uint_value(4294967296)]))
    add(_case("error l above max", "errors", "pack", ">l", [int_value(2147483648)]))
    add(_case("error L above max", "errors", "pack", ">L", [uint_value(4294967296)]))
    add(
        _case("error half overflow high", "errors", "pack", ">e", [_float_bits_from_value(65520.0)])
    )
    add(
        _case(
            "error half overflow negative",
            "errors",
            "pack",
            ">e",
            [_float_bits_from_value(-65520.0)],
        )
    )
    add(
        _case(
            "error float overflow threshold",
            "errors",
            "pack",
            ">f",
            [_float_bits_from_value(3.4028235677973366e38)],
        )
    )
    add(_case("error float overflow huge", "errors", "pack", ">f", [_float_bits_from_value(1e39)]))
    add(_case("error wrong type int float", "errors", "pack", ">i", [_float_bits_from_value(1.0)]))
    add(_case("error wrong type int bytes", "errors", "pack", ">i", [bytes_value(b"x")]))
    add(_case("error wrong type s int", "errors", "pack", ">4s", [int_value(1)]))
    add(_case("error wrong type p int", "errors", "pack", ">4p", [int_value(1)]))
    add(_case("error c length two", "errors", "pack", ">c", [bytes_value(b"ab")]))
    add(_case("error c empty", "errors", "pack", ">c", [bytes_value(b"")]))
    add(_case("error pack expected zero", "errors", "pack", ">i"))
    add(_case("error pack expected extra", "errors", "pack", ">i", [int_value(1), int_value(2)]))
    add(_case("error string value count", "errors", "pack", ">4s"))
    add(_case("error bad char", "errors", "calcsize", ">z"))
    add(_case("error bad char with count", "errors", "calcsize", ">2z"))
    add(_case("error count without code", "errors", "calcsize", ">0"))
    add(_case("error count at end after item", "errors", "calcsize", ">i0"))
    add(_case("error count separated by space", "errors", "calcsize", ">i 2"))
    add(_case("error whitespace inside count", "errors", "calcsize", ">2 i"))
    add(_case("error non-ascii char", "errors", "calcsize", ">é"))
    add(_case("error count overflow", "errors", "calcsize", ">999999999999999999999i"))
    add(_case("error total size overflow", "errors", "calcsize", ">9223372036854775807i"))
    add(
        _case("error huge string size overflow", "errors", "calcsize", ">100000000000000000000000s")
    )
    add(_case("error unpack short", "errors", "unpack", ">i", buffer=bytes.fromhex("000000")))
    add(_case("error unpack long", "errors", "unpack", ">i", buffer=bytes.fromhex("0000000000")))
    add(
        _case(
            "error unpack_from offset far",
            "errors",
            "unpack_from",
            ">i",
            buffer=bytes.fromhex("0000000000000000"),
            offset=6,
        )
    )
    add(
        _case(
            "error unpack_from short buffer",
            "errors",
            "unpack_from",
            ">i",
            buffer=bytes.fromhex("0000"),
            offset=0,
        )
    )
    add(
        _case(
            "error pack_into short",
            "errors",
            "pack_into",
            ">i",
            buffer=bytes.fromhex("000000"),
            offset=0,
            values=[int_value(1)],
        )
    )
    add(
        _case(
            "error pack_into offset far",
            "errors",
            "pack_into",
            ">h",
            buffer=bytes.fromhex("0000"),
            offset=3,
            values=[int_value(1)],
        )
    )
    add(
        _case(
            "error iter nonmultiple", "errors", "iter_unpack", ">h", buffer=bytes.fromhex("000100")
        )
    )
    add(_case("error iter zero size", "errors", "iter_unpack", ">0p"))
    add(_case("error B negative signed kind", "errors", "pack", ">B", [int_value(-1)]))
    add(_case("error Q negative signed kind", "errors", "pack", ">Q", [int_value(-1)]))

    # 12. Intentional deviations
    add(
        _case(
            "deviation unprefixed calcsize",
            "deviations",
            "calcsize",
            "i",
            deviation="deferred_native",
            notes="CPython defaults to native @; native rejects unprefixed formats",
        )
    )
    add(
        _case(
            "deviation native @ calcsize",
            "deviations",
            "calcsize",
            "@i",
            deviation="deferred_native",
            notes="native @ alignment deferred",
        )
    )
    add(
        _case(
            "deviation native n calcsize",
            "deviations",
            "calcsize",
            "n",
            deviation="deferred_native",
            notes="prefixed-equivalent native n deferred",
        )
    )
    add(
        _case(
            "deviation standard n rejected",
            "deviations",
            "calcsize",
            ">n",
            deviation="deferred_native_code",
            notes="CPython rejects native code in standard mode; native reports deferred code",
        )
    )
    add(
        _case(
            "deviation standard N rejected",
            "deviations",
            "calcsize",
            ">N",
            deviation="deferred_native_code",
        )
    )
    add(
        _case(
            "deviation standard P rejected",
            "deviations",
            "calcsize",
            ">P",
            deviation="deferred_native_code",
        )
    )
    add(
        _case(
            "deviation zero pascal unpack",
            "deviations",
            "unpack",
            ">0p",
            deviation="zero_pascal_unpack",
            notes="CPython 3.12.3 raises SystemError; native returns empty bytes",
        )
    )
    add(
        _case(
            "deviation zero pascal unpack_from",
            "deviations",
            "unpack_from",
            ">0p",
            buffer=bytes.fromhex("112233"),
            offset=1,
            deviation="zero_pascal_unpack",
            notes="CPython 3.12.3 raises SystemError; native returns empty bytes",
        )
    )
    add(
        _case(
            "deviation zero pascal pack_into",
            "deviations",
            "pack_into",
            ">0p",
            buffer=bytes.fromhex("aaaaaaaa"),
            offset=0,
            values=[bytes_value(b"")],
            deviation="zero_pascal_pack_into",
            notes="CPython writes a stray 0xff length byte despite size 0; native writes nothing",
        )
    )
    add(
        _case(
            "deviation zero pascal format_pack_into",
            "deviations",
            "format_pack_into",
            ">0p",
            buffer=bytes.fromhex("bbbbbbbb"),
            offset=1,
            values=[bytes_value(b"")],
            deviation="zero_pascal_pack_into",
            notes="CPython writes a stray 0xff length byte despite size 0; native writes nothing",
        )
    )
    add(
        _case(
            "deviation negative unpack_from",
            "deviations",
            "unpack_from",
            ">i",
            buffer=bytes.fromhex("0000000000000000"),
            offset=-4,
            deviation="negative_offset",
            notes="CPython accepts a narrow negative-offset window; native rejects all negatives",
        )
    )
    add(
        _case(
            "deviation negative pack_into",
            "deviations",
            "pack_into",
            ">i",
            buffer=bytes.fromhex("0000000000000000"),
            offset=-4,
            values=[int_value(1)],
            deviation="negative_offset",
        )
    )
    add(
        _case(
            "deviation allocation guard calcsize",
            "deviations",
            "calcsize",
            ">2000000000s",
            deviation="allocation_guard_note",
            notes="calcsize parity; pack allocation guard tested separately",
        )
    )

    return cases


def _random_float_pool(rng: random.Random, count: int) -> list[dict[str, Any]]:
    values: list[dict[str, Any]] = []
    for _ in range(count):
        values.append(float_bits(_random_float_bits(rng)))
    return values


def integer_random_cases(seed: int = SEED_INTEGER, count: int = 500) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        prefix = rng.choice(["<", ">", "!", "="])
        code = rng.choice(INT_CODES)
        repeat = rng.choice([1, 1, 1, 2, 3, 4])
        format_string = prefix + (str(repeat) if repeat != 1 else "") + code
        width = CODE_WIDTHS[code]
        if rng.random() < 0.6:
            if code in SIGNED_CODES:
                values = [int_value(_random_signed(code, rng)) for _ in range(repeat)]
            else:
                values = [uint_value(_random_unsigned(code, rng)) for _ in range(repeat)]
            cases.append(
                Case(
                    op="pack",
                    format=format_string,
                    values=values,
                    category="random_integer",
                    seed=seed,
                    index=index,
                )
            )
        else:
            buffer = bytes(rng.randrange(256) for _ in range(width * repeat))
            cases.append(
                Case(
                    op="unpack",
                    format=format_string,
                    buffer=buffer,
                    category="random_integer",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def float_random_cases(seed: int = SEED_FLOAT, count: int = 1000) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        prefix = rng.choice(["<", ">", "!", "="])
        code = rng.choice(FLOAT_CODES)
        repeat = rng.choice([1, 1, 2, 3])
        format_string = prefix + (str(repeat) if repeat != 1 else "") + code
        width = CODE_WIDTHS[code]
        if rng.random() < 0.6:
            values = _random_float_pool(rng, repeat)
            cases.append(
                Case(
                    op="pack",
                    format=format_string,
                    values=values,
                    category="random_float",
                    seed=seed,
                    index=index,
                )
            )
        else:
            buffer = bytes(rng.randrange(256) for _ in range(width * repeat))
            cases.append(
                Case(
                    op="unpack",
                    format=format_string,
                    buffer=buffer,
                    category="random_float",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def bool_random_cases(seed: int = SEED_BOOL, count: int = 100) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        prefix = rng.choice(["<", ">", "!", "="])
        repeat = rng.choice([1, 1, 2, 3, 4])
        format_string = prefix + (str(repeat) if repeat != 1 else "") + "?"
        if rng.random() < 0.6:
            values = [bool_value(bool(rng.randrange(2))) for _ in range(repeat)]
            cases.append(
                Case(
                    op="pack",
                    format=format_string,
                    values=values,
                    category="random_bool",
                    seed=seed,
                    index=index,
                )
            )
        else:
            buffer = bytes(rng.randrange(256) for _ in range(repeat))
            cases.append(
                Case(
                    op="unpack",
                    format=format_string,
                    buffer=buffer,
                    category="random_bool",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def _random_bytes(rng: random.Random, length: int) -> bytes:
    return bytes(rng.randrange(256) for _ in range(length))


def string_random_cases(seed: int = SEED_STRING, count: int = 300) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        prefix = rng.choice(["<", ">", "!", "="])
        code = rng.choice(["c", "s", "p"])
        if code == "c":
            repeat = rng.choice([1, 1, 2, 3, 4])
            format_string = prefix + (str(repeat) if repeat != 1 else "") + "c"
            if rng.random() < 0.55:
                values = [bytes_value(_random_bytes(rng, 1)) for _ in range(repeat)]
                cases.append(
                    Case(
                        op="pack",
                        format=format_string,
                        values=values,
                        category="random_string",
                        seed=seed,
                        index=index,
                    )
                )
            else:
                buffer = _random_bytes(rng, repeat)
                cases.append(
                    Case(
                        op="unpack",
                        format=format_string,
                        buffer=buffer,
                        category="random_string",
                        seed=seed,
                        index=index,
                    )
                )
            continue
        if code == "s":
            field_count = rng.choice([0, 1, 2, 4, 8, 16, rng.randint(0, 40)])
            format_string = prefix + str(field_count) + "s"
            if rng.random() < 0.55:
                length = rng.choice(
                    [
                        0,
                        field_count,
                        max(0, field_count - 1),
                        field_count + 1,
                        field_count + 5,
                        rng.randint(0, 45),
                    ]
                )
                values = [bytes_value(_random_bytes(rng, length))]
                cases.append(
                    Case(
                        op="pack",
                        format=format_string,
                        values=values,
                        category="random_string",
                        seed=seed,
                        index=index,
                    )
                )
            else:
                buffer = _random_bytes(rng, field_count)
                cases.append(
                    Case(
                        op="unpack",
                        format=format_string,
                        buffer=buffer,
                        category="random_string",
                        seed=seed,
                        index=index,
                    )
                )
            continue
        field_count = rng.choice([1, 2, 3, 5, 16, 255, 256, 300, rng.randint(1, 40)])
        format_string = prefix + str(field_count) + "p"
        if rng.random() < 0.55:
            length = rng.choice(
                [0, 1, field_count, max(0, field_count - 1), field_count + 1, rng.randint(0, 302)]
            )
            values = [bytes_value(_random_bytes(rng, length))]
            cases.append(
                Case(
                    op="pack",
                    format=format_string,
                    values=values,
                    category="random_string",
                    seed=seed,
                    index=index,
                )
            )
        else:
            buffer = _random_bytes(rng, field_count)
            cases.append(
                Case(
                    op="unpack",
                    format=format_string,
                    buffer=buffer,
                    category="random_string",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def _safe_float_value(code: str, rng: random.Random) -> dict[str, Any]:
    if rng.random() < 0.5:
        if code == "e":
            value = rng.choice([0.0, -0.0, 1.0, -1.0, 0.5, 0.1, 65504.0, 65519.0, 2.0**-24])
        elif code == "f":
            value = rng.choice([0.0, -0.0, 1.0, -1.0, 0.5, 0.1, 1.0 / 3.0, 3.4028235e38])
        else:
            value = rng.choice([0.0, -0.0, 1.0, -1.5, 0.1, 1.0 / 3.0, 1.7976931348623157e308])
        return _float_bits_from_value(value)
    return float_bits(_random_float_bits(rng))


def _values_for_format(format_string: str, rng: random.Random) -> list[dict[str, Any]]:
    values: list[dict[str, Any]] = []
    for field in parse_fields(format_string):
        symbol = chr(field["symbol"])
        count = field["count"]
        if symbol == "x":
            continue
        if symbol == "s":
            length = rng.choice([0, count, max(0, count - 1), count + 1, rng.randint(0, count + 4)])
            values.append(bytes_value(_random_bytes(rng, length)))
        elif symbol == "p":
            length = rng.choice(
                [
                    0,
                    1,
                    count,
                    max(0, count - 1),
                    min(302, count + 1),
                    rng.randint(0, min(302, count + 5)),
                ]
            )
            values.append(bytes_value(_random_bytes(rng, length)))
        elif symbol == "c":
            values.extend(bytes_value(_random_bytes(rng, 1)) for _ in range(count))
        elif symbol == "?":
            values.extend(bool_value(bool(rng.randrange(2))) for _ in range(count))
        elif symbol in FLOAT_CODES:
            values.extend(_safe_float_value(symbol, rng) for _ in range(count))
        elif symbol in SIGNED_CODES:
            values.extend(int_value(_random_signed(symbol, rng)) for _ in range(count))
        elif symbol in UNSIGNED_CODES:
            values.extend(uint_value(_random_unsigned(symbol, rng)) for _ in range(count))
        else:
            raise AssertionError(f"unexpected symbol {symbol!r}")
    return values


def _random_format_parts(rng: random.Random, max_fields: int = 5) -> str:
    prefix = rng.choice(["<", ">", "!", "="])
    field_count = rng.randint(1, max_fields)
    tokens: list[str] = []
    for _ in range(field_count):
        symbol = rng.choice(list("xcbB?hHiIlLqQefdsp"))
        if symbol in "xp":
            repeat = rng.choice([1, 1, 2, 3, 5, 8])
        elif symbol == "s":
            repeat = rng.choice([0, 1, 2, 4, 8, 16])
        else:
            repeat = rng.choice([1, 1, 1, 2, 3])
        count_text = f"0{repeat}" if rng.random() < 0.2 and repeat < 100 else str(repeat)
        tokens.append(count_text + symbol)
    separator = rng.choice(["", " ", "  ", "\t"])
    format_string = prefix + separator.join(tokens)
    if rng.random() < 0.2:
        format_string += rng.choice([" ", "  ", "\t"])
    return format_string


def mixed_random_cases(seed: int = SEED_MIXED, count: int = 500) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        format_string = _random_format_parts(rng)
        size = expected_size(format_string)
        if rng.random() < 0.55:
            values = _values_for_format(format_string, rng)
            cases.append(
                Case(
                    op="pack",
                    format=format_string,
                    values=values,
                    category="random_mixed",
                    seed=seed,
                    index=index,
                )
            )
        else:
            buffer = _random_bytes(rng, size)
            cases.append(
                Case(
                    op="unpack",
                    format=format_string,
                    buffer=buffer,
                    category="random_mixed",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def _invalid_format(rng: random.Random) -> str:
    choices = [
        ">z",
        ">iZ",
        "<i!",
        ">\x7f",
        ">é",
        ">0",
        ">123",
        ">i 2",
        ">i0",
        ">02",
        ">2 i",
        ">3\tx",
        ">999999999999999999999i",
        ">9223372036854775807i",
        ">100000000000000000000000s",
        ">2z",
        "<?@",
    ]
    return rng.choice(choices)


def format_random_cases(seed: int = SEED_FORMAT, count: int = 500) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    for index in range(count):
        if index % 5 == 4:
            format_string = _invalid_format(rng)
            cases.append(
                Case(
                    op="calcsize",
                    format=format_string,
                    category="random_format",
                    seed=seed,
                    index=index,
                )
            )
            continue
        format_string = _random_format_parts(rng, max_fields=4)
        if rng.random() < 0.2:
            # valid format with no fields
            format_string = rng.choice(
                [
                    "",
                    "   ",
                    rng.choice(["<", ">", "!", "="]),
                    rng.choice(["<", ">", "!", "="]) + " ",
                ]
            )
        op = "format_info" if index % 7 == 0 else "calcsize"
        cases.append(
            Case(
                op=op,
                format=format_string,
                category="random_format",
                seed=seed,
                index=index,
            )
        )
    return cases


def offset_random_cases(seed: int = SEED_OFFSET, count: int = 500) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    formats = [">h", "<i", ">2h", "<e", "!Q", ">4s", ">b3x", "=i", "<d", ">?", ">2?", ">5p"]
    for index in range(count):
        format_string = rng.choice(formats)
        size = expected_size(format_string)
        op = rng.choice(["unpack_from", "pack_into"])
        extra = rng.choice([0, 0, 1, 2, 5, 8])
        if op == "unpack_from":
            if rng.random() < 0.75:
                buffer = _random_bytes(rng, size + extra)
                max_offset = len(buffer) - size
                if max_offset >= 0:
                    offset = rng.choice([0, max_offset, rng.randint(0, max_offset)])
                else:
                    offset = 0
            else:
                buffer = _random_bytes(rng, max(0, size - 1))
                offset = rng.choice([0, 1, size, size + 3])
            cases.append(
                Case(
                    op=op,
                    format=format_string,
                    buffer=buffer,
                    offset=offset,
                    category="random_offset",
                    seed=seed,
                    index=index,
                )
            )
        else:
            values = _values_for_format(format_string, rng)
            if rng.random() < 0.75:
                buffer = _random_bytes(rng, size + extra)
                max_offset = len(buffer) - size
                offset = (
                    0
                    if max_offset <= 0
                    else rng.choice([0, max_offset, rng.randint(0, max_offset)])
                )
            else:
                buffer = _random_bytes(rng, max(0, size - 1))
                offset = rng.choice([0, 1, size, size + 2])
            cases.append(
                Case(
                    op=op,
                    format=format_string,
                    buffer=buffer,
                    offset=offset,
                    values=values,
                    category="random_offset",
                    seed=seed,
                    index=index,
                )
            )
    return cases


def records_random_cases(seed: int = SEED_RECORDS, count: int = 300) -> list[Case]:
    rng = random.Random(seed)
    cases: list[Case] = []
    formats = [">h", "<i", ">2h", ">4s", "<e", "!Q", ">b?", ">3c", ">2p", ">h3x"]
    invalid_formats = [">0s", "<0i", ">0p", ""]
    for index in range(count):
        if rng.random() < 0.15:
            format_string = rng.choice(invalid_formats)
            buffer = b"" if rng.random() < 0.5 else _random_bytes(rng, 2)
            op = rng.choice(["iter_unpack", "format_iter_unpack"])
            cases.append(
                Case(
                    op=op,
                    format=format_string,
                    buffer=buffer,
                    category="random_records",
                    seed=seed,
                    index=index,
                )
            )
            continue
        format_string = rng.choice(formats)
        size = expected_size(format_string)
        records = rng.randint(0, 5)
        if rng.random() < 0.8:
            buffer = _random_bytes(rng, size * records)
        else:
            buffer = _random_bytes(rng, size * records + rng.choice([1, 2, 3]))
        op = rng.choice(["iter_unpack", "format_iter_unpack"])
        cases.append(
            Case(
                op=op,
                format=format_string,
                buffer=buffer,
                category="random_records",
                seed=seed,
                index=index,
            )
        )
    return cases


def _error_case(rng: random.Random, seed: int, index: int) -> Case:
    choice = rng.randrange(10)
    if choice == 0:
        code = rng.choice("bBhHiIlL")
        if code in SIGNED_CODES:
            minimum, maximum = SIGNED_RANGES[code]
            value = rng.choice(
                [
                    minimum - 1,
                    maximum + 1,
                    minimum - rng.randint(1, 1000),
                    maximum + rng.randint(1, 1000),
                ]
            )
            return Case(
                op="pack",
                format=">" + code,
                values=[int_value(value)],
                category="random_error",
                seed=seed,
                index=index,
            )
        _, maximum = UNSIGNED_RANGES[code]
        value = maximum + rng.randint(1, 1000)
        return Case(
            op="pack",
            format=">" + code,
            values=[uint_value(value)],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 1:
        code = rng.choice(FLOAT_CODES)
        if code == "e":
            value = rng.choice([65520.0, -65520.0, 1e39, -1e39])
            return Case(
                op="pack",
                format=">e",
                values=[_float_bits_from_value(value)],
                category="random_error",
                seed=seed,
                index=index,
            )
        value = rng.choice([3.4028235677973366e38, 1e39, -1e39])
        return Case(
            op="pack",
            format=">f",
            values=[_float_bits_from_value(value)],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 2:
        code = rng.choice(INT_CODES)
        return Case(
            op="pack",
            format=">" + code,
            values=[_float_bits_from_value(1.0)],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 3:
        code = rng.choice("sp")
        return Case(
            op="pack",
            format=">4" + code,
            values=[int_value(1)],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 4:
        length = rng.choice([0, 2, 3])
        return Case(
            op="pack",
            format=">c",
            values=[bytes_value(_bytes_of(0x41, length))],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 5:
        format_string = _random_format_parts(rng, max_fields=2)
        expected = parse_fields(format_string)
        value_count = sum(
            0
            if chr(field["symbol"]) == "x"
            else (1 if chr(field["symbol"]) in "sp" else field["count"])
            for field in expected
        )
        count = max(0, value_count - 1) if rng.random() < 0.5 else value_count + 1
        values = [_values_for_format(format_string, rng)]
        # Flatten generated values and slice to the wrong requested count.
        flat: list[dict[str, Any]] = []
        for group in values:
            if isinstance(group, list):
                flat.extend(group)
            else:
                flat.append(group)
        while len(flat) < count:
            flat.append(int_value(0))
        return Case(
            op="pack",
            format=format_string,
            values=flat[:count],
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 6:
        return Case(
            op="calcsize",
            format=_invalid_format(rng),
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 7:
        format_string = rng.choice([">h", "<i", ">4s", ">2h"])
        size = expected_size(format_string)
        if rng.random() < 0.5:
            buffer = _random_bytes(rng, max(0, size - 1))
            op = "unpack"
        else:
            buffer = _random_bytes(rng, size + 1)
            op = "unpack"
        return Case(
            op=op,
            format=format_string,
            buffer=buffer,
            category="random_error",
            seed=seed,
            index=index,
        )
    if choice == 8:
        format_string = rng.choice([">i", "<h", ">Q"])
        size = expected_size(format_string)
        if rng.random() < 0.5:
            values = _values_for_format(format_string, rng)
            return Case(
                op="pack_into",
                format=format_string,
                buffer=_random_bytes(rng, size + 2),
                offset=size + 1,
                values=values,
                category="random_error",
                seed=seed,
                index=index,
            )
        return Case(
            op="unpack_from",
            format=format_string,
            buffer=_random_bytes(rng, size + 2),
            offset=size + 1,
            category="random_error",
            seed=seed,
            index=index,
        )
    format_string = rng.choice([">i", "<h", ">2h", ">4s"])
    size = expected_size(format_string)
    if rng.random() < 0.5:
        buffer = _random_bytes(rng, size * rng.randint(1, 3) + rng.choice([1, 2]))
        return Case(
            op="iter_unpack",
            format=format_string,
            buffer=buffer,
            category="random_error",
            seed=seed,
            index=index,
        )
    return Case(
        op="iter_unpack",
        format=rng.choice([">0s", "<0i", ">0p", ""]),
        buffer=_random_bytes(rng, rng.choice([0, 1, 2])),
        category="random_error",
        seed=seed,
        index=index,
    )


def error_random_cases(seed: int = SEED_ERROR, count: int = 300) -> list[Case]:
    rng = random.Random(seed)
    return [_error_case(rng, seed, index) for index in range(count)]


RANDOM_CATEGORIES: dict[str, tuple[int, Any, int]] = {
    "random_integer": (SEED_INTEGER, integer_random_cases, 500),
    "random_float": (SEED_FLOAT, float_random_cases, 1000),
    "random_bool": (SEED_BOOL, bool_random_cases, 100),
    "random_string": (SEED_STRING, string_random_cases, 300),
    "random_mixed": (SEED_MIXED, mixed_random_cases, 500),
    "random_format": (SEED_FORMAT, format_random_cases, 500),
    "random_offset": (SEED_OFFSET, offset_random_cases, 500),
    "random_records": (SEED_RECORDS, records_random_cases, 300),
    "random_error": (SEED_ERROR, error_random_cases, 300),
}
