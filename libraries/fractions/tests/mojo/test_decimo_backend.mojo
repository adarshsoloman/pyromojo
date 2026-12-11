"""Compile-time/runtime smoke test for the pinned Decimo BigInt backend."""

from decimo import BigInt, Rational


def main() raises:
    var source = BigInt("123456789012345678901234567890")
    var independent = source.copy()
    independent += 1
    assert String(source) == "123456789012345678901234567890"
    assert String(independent) == "123456789012345678901234567891"

    var negative = BigInt(-17)
    var positive = BigInt(5)
    assert String(negative // positive) == "-4"
    assert String(negative % positive) == "3"
    assert negative < positive
    assert String(Rational(BigInt(1), BigInt(2)).to_float()) == "0.5"
