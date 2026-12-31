"""Probe overloads by arity, keyword-only defaults, and String name helpers."""

from std.collections import List


def make() -> Int:
    return 0


def make(data: Span[UInt8, _], *, digest_size: Int = 32, upper: Bool = False) -> Int:
    var base = len(data) + digest_size
    return base + 1 if upper else base


def main():
    var data = List[UInt8](capacity=3)
    data.append(97)
    data.append(98)
    data.append(99)
    var name = String("SHA256")
    var lowered = name.lower()
    print(
        "overload_empty:",
        make(),
        "overload_data:",
        make(Span(data)),
        "keyword_size:",
        make(Span(data), digest_size=16),
        "keyword_bool:",
        make(Span(data), upper=True),
        "lower:",
        lowered,
        "byte_length:",
        name.byte_length(),
        "as_bytes_len:",
        len(name.as_bytes()),
    )
