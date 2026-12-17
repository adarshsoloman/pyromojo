"""Independent parser for the supported struct format subset.

This module is intentionally separate from the Mojo implementation and from
CPython's ``struct`` module. It computes the documented standard-mode layout
and expected unpacked value kinds so the oracle runner can attach type
information that Python's tuples do not carry.
"""

from __future__ import annotations

ASCII_SPACE = " \t\n\r\v\f"
PREFIXES = "=<>!"

SIGNED_WIDTHS = {"b": 1, "h": 2, "i": 4, "l": 4, "q": 8}
UNSIGNED_WIDTHS = {"B": 1, "H": 2, "I": 4, "L": 4, "Q": 8}
FLOAT_WIDTHS = {"e": 2, "f": 4, "d": 8}
SUPPORTED = set(SIGNED_WIDTHS) | set(UNSIGNED_WIDTHS) | set(FLOAT_WIDTHS) | set("xcsp?")
DEFERRED = set("nNP")


class FormatSpecError(ValueError):
    """The format is not in the supported standard-mode subset."""


def _is_ascii_digit(character: str) -> bool:
    return "0" <= character <= "9"


def parse_fields(format_string: str) -> list[dict[str, int]]:
    """Return semantic FieldSpec dictionaries for a supported format."""
    if format_string == "":
        return []
    if all(character in ASCII_SPACE for character in format_string):
        return []
    if format_string[0] not in PREFIXES:
        raise FormatSpecError("native/unprefixed formats are not supported")

    fields: list[dict[str, int]] = []
    position = 1
    total = 0
    length = len(format_string)
    while position < length:
        while position < length and format_string[position] in ASCII_SPACE:
            position += 1
        if position >= length:
            break

        digit_start = position
        while position < length and _is_ascii_digit(format_string[position]):
            position += 1
        if position > digit_start:
            if position >= length:
                raise FormatSpecError("repeat count without format specifier")
            if format_string[position] in ASCII_SPACE:
                raise FormatSpecError("bad char after repeat count")
            count = int(format_string[digit_start:position])
        else:
            count = 1

        code = format_string[position]
        position += 1
        if code in DEFERRED:
            raise FormatSpecError(f"deferred native format code {code!r}")
        if code not in SUPPORTED:
            raise FormatSpecError(f"bad char {code!r}")

        if code in "xcsp":
            size = count
        else:
            if code == "?":
                width = 1
            elif code in SIGNED_WIDTHS:
                width = SIGNED_WIDTHS[code]
            elif code in UNSIGNED_WIDTHS:
                width = UNSIGNED_WIDTHS[code]
            else:
                width = FLOAT_WIDTHS[code]
            size = width * count

        fields.append(
            {
                "symbol": ord(code),
                "count": count,
                "offset": total,
                "size": size,
                "alignment": 1,
            }
        )
        total += size
    return fields


def expected_size(format_string: str) -> int:
    return sum(field["size"] for field in parse_fields(format_string))


def expected_fields(format_string: str) -> list[dict[str, int]]:
    return parse_fields(format_string)


def unpacked_value_kinds(format_string: str) -> list[str]:
    """Return the native StructValue tag names expected for unpack output."""
    kinds: list[str] = []
    for field in parse_fields(format_string):
        symbol = chr(field["symbol"])
        count = field["count"]
        if symbol == "x":
            continue
        if symbol in "sp":
            kinds.append("bytes")
            continue
        if symbol == "c":
            kind = "bytes"
        elif symbol == "?":
            kind = "bool"
        elif symbol in FLOAT_WIDTHS:
            kind = "float"
        elif symbol in SIGNED_WIDTHS:
            kind = "int"
        elif symbol in UNSIGNED_WIDTHS:
            kind = "uint"
        else:
            raise FormatSpecError(f"unsupported code {symbol!r}")
        kinds.extend([kind] * count)
    return kinds
