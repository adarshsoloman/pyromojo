"""Probe Mojo 1.2.0 error handling, overloads and string-building for the API."""

from std.collections import List


def parse_like(text: String) raises -> Int:
    if text.byte_length() == 0:
        raise Error("value: empty address")
    return Int(text)


def construct() -> Int:
    return 0


def construct(version: Int) -> Int:
    return version


def construct_or_default(version: Int, strict: Bool = True) -> Int:
    return version if strict else -version


def main() raises:
    # Overloads and defaults.
    print(
        "overloads:",
        construct(),
        construct(4),
        construct_or_default(4),
        construct_or_default(4, False),
    )

    # Error raising and catching plain Error with prefixes.
    try:
        var ignored = parse_like("")
        print("error_unexpected:", ignored)
    except e:
        print("error_message:", String(e))

    try:
        var ignored2 = parse_like("not-a-number")
        print("error2_unexpected:", ignored2)
    except e:
        print("error2_message:", String(e))

    # Building strings from byte buffers.
    var buffer = List[UInt8](capacity=8)
    for i in range(4):
        buffer.append(UInt8(65 + i))
    var built = String(from_utf8=Span(buffer))
    print("built:", built, "len:", built.byte_length())

    # Decimal formatting helpers.
    var number = 42
    print("format:", String(number), "prefix:", String(number) + String("!"))

    # String comparison and equality.
    print("eq:", String("a") == String("a"), "lt:", String("a") < String("b"))
