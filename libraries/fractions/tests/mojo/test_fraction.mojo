"""Native tests for arbitrary-precision Fraction invariants and operations."""

from decimo import BigInt
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_fractions import Fraction


def assert_fraction(
    value: Fraction, numerator: String, denominator: String
) raises:
    var ratio = value.as_integer_ratio()
    assert_equal(String(ratio[0]), numerator)
    assert_equal(String(ratio[1]), denominator)


def test_construction_and_normalization() raises:
    assert_fraction(Fraction(), "0", "1")
    assert_fraction(Fraction(6, -8), "-3", "4")
    assert_fraction(Fraction(-6, -8), "3", "4")
    assert_fraction(Fraction(0, -99), "0", "1")
    assert_fraction(Fraction(42), "42", "1")
    assert_fraction(Fraction("-12/30"), "-2", "5")
    assert_fraction(Fraction("1.25"), "5", "4")
    assert_fraction(Fraction("-1.25e2"), "-125", "1")
    assert_fraction(Fraction(".125e1"), "5", "4")
    with assert_raises(contains="invalid Fraction string"):
        _ = Fraction(".")
    with assert_raises(contains="invalid Fraction string"):
        _ = Fraction("e3")
    with assert_raises(contains="denominator cannot be zero"):
        _ = Fraction(1, 0)


def test_arbitrary_precision_and_copy_ownership() raises:
    var numerator = BigInt("1234567890123456789012345678901234567890")
    var denominator = BigInt("987654321098765432109876543210")
    var original = Fraction(numerator, denominator)
    var copied = Fraction(copy=original)
    var original_ratio = original.as_integer_ratio()

    assert_equal(
        String(original_ratio[0]), "13717421001371742100137174210013717421"
    )
    assert_equal(String(original_ratio[1]), "10973936901097393690109739369")
    assert_equal(original, copied)
    assert_true(original.numerator() > BigInt("9223372036854775807"))

    var changed_input = numerator.copy()
    var changed_denominator = denominator.copy()
    var owned = Fraction(changed_input, changed_denominator)
    var owned_before = Fraction(copy=owned)
    changed_input += 1
    changed_denominator += 1
    assert_equal(owned, owned_before)
    var returned_numerator = owned.numerator()
    var returned_denominator = owned.denominator()
    returned_numerator += 1
    returned_denominator += 1
    assert_true(owned.numerator() != returned_numerator)
    assert_true(owned.denominator() != returned_denominator)


def test_exact_arithmetic_and_cross_cancellation() raises:
    var a = Fraction(2, 3)
    var b = Fraction(9, 10)
    assert_fraction(a + b, "47", "30")
    assert_fraction(a - b, "-7", "30")
    assert_fraction(a * b, "3", "5")
    assert_fraction(a / b, "20", "27")
    assert_fraction(
        Fraction(1, 1000000000) + Fraction(1, 1000000001),
        "2000000001",
        "1000000001000000000",
    )
    assert_fraction(Fraction(1000000000, 3) * Fraction(3, 1000000000), "1", "1")
    with assert_raises(contains="division by zero"):
        _ = a / Fraction()


def test_reduced_operation_ownership_and_canonical_zero() raises:
    var left = Fraction(6, 35)
    var right = Fraction(-14, 15)
    var left_before = Fraction(copy=left)
    var right_before = Fraction(copy=right)

    var product = left * right
    assert_fraction(product, "-4", "25")
    assert_fraction(left + right, "-16", "21")
    assert_fraction(left**2, "36", "1225")
    assert_fraction(Fraction() * right, "0", "1")
    assert_fraction(left - left, "0", "1")
    assert_equal(left, left_before)
    assert_equal(right, right_before)

    var returned_numerator = product.numerator()
    returned_numerator += 1
    assert_fraction(product, "-4", "25")


def test_exact_comparison_and_representation() raises:
    var equivalent_a = Fraction(2, 4)
    var equivalent_b = Fraction(1, 2)
    assert_true(equivalent_a == equivalent_b)
    assert_true(Fraction(-1, 3) < Fraction(0))
    assert_true(Fraction(2, 3) > Fraction(1, 2))
    assert_true(Fraction(2, 3) <= Fraction(4, 6))
    assert_true(Fraction(2, 3) >= Fraction(4, 6))
    assert_true(Fraction(1, 2) < 1)
    assert_true(Fraction(2) == 2)
    assert_true(Fraction(-1, 2) > -1)
    assert_true(Fraction(3, 2) >= 1)
    assert_equal(Fraction(3, 7).to_string(), "3/7")
    assert_equal(Fraction(4).to_string(), "4")
    assert_equal(Fraction(3, 7).__repr__(), "Fraction(3, 7)")


def test_floor_modulo_divmod_python_semantics() raises:
    var quotient_and_remainder = Fraction(-7, 3).__divmod__(Fraction(2, 3))
    assert_equal(String(quotient_and_remainder[0]), "-4")
    assert_fraction(quotient_and_remainder[1], "1", "3")
    assert_fraction(Fraction(-7, 3) % Fraction(2, 3), "1", "3")
    assert_equal(String(Fraction(7, 3) // Fraction(-2, 3)), "-4")
    var negative_divisor = Fraction(-7, 3).__divmod__(Fraction(-2, 3))
    assert_equal(String(negative_divisor[0]), "3")
    assert_fraction(negative_divisor[1], "-1", "3")
    assert_true(
        Fraction(-7, 3)
        == Fraction(negative_divisor[0]) * Fraction(-2, 3) + negative_divisor[1]
    )
    assert_fraction(Fraction(-7, 3), "-7", "3")
    with assert_raises(contains="division by zero"):
        _ = Fraction(1) % Fraction(0)


def test_integer_powers_and_unary_operations() raises:
    assert_fraction(Fraction(-2, 3) ** 3, "-8", "27")
    assert_fraction(Fraction(-2, 3) ** -2, "9", "4")
    assert_fraction(+Fraction(-2, 3), "-2", "3")
    assert_fraction(-Fraction(-2, 3), "2", "3")
    assert_fraction(Fraction(-2, 3).__abs__(), "2", "3")
    with assert_raises(contains="zero cannot be raised"):
        _ = Fraction(0) ** -1

    var minimum_exponent = Int64(-9223372036854775807) - 1
    assert_fraction(Fraction(-1) ** minimum_exponent, "1", "1")
    assert_fraction(Fraction(-1) ** Int64(9223372036854775807), "-1", "1")
    assert_fraction(
        Fraction(2, 3) ** Int64(-100),
        String(BigInt(3) ** 100),
        String(BigInt(2) ** 100),
    )


def test_conversions_and_rounding() raises:
    assert_equal(String(Fraction(-7, 3).to_int()), "-2")
    assert_equal(String(Fraction(-7, 3).floor()), "-3")
    assert_equal(String(Fraction(7, 3).ceil()), "3")
    assert_equal(String(Fraction(5, 2).round()), "2")
    assert_equal(String(Fraction(7, 2).round()), "4")
    assert_equal(String(Fraction(-5, 2).round()), "-2")
    assert_equal(String(Fraction(-7, 2).round()), "-4")
    assert_equal(String(Fraction(-7, 3).round()), "-2")
    assert_equal(String(Fraction(-8, 3).round()), "-3")
    assert_true(Fraction(4, 2).is_integer())
    assert_true(not Fraction(3, 2).is_integer())
    assert_equal(Fraction(1, 2).to_float(), 0.5)
    assert_fraction(
        Fraction.from_float(0.1), "3602879701896397", "36028797018963968"
    )
    assert_fraction(Fraction.from_float(-0.0), "0", "1")
    var smallest = Fraction.from_float(5.0e-324)
    var smallest_ratio = smallest.as_integer_ratio()
    assert_equal(String(smallest_ratio[0]), "1")
    assert_equal(String(smallest_ratio[1]), String(BigInt(2) ** 1074))
    assert_equal(smallest.to_float(), 5.0e-324)
    with assert_raises(contains="overflow"):
        _ = (Fraction(2) ** Int64(1024)).to_float()


def test_limit_denominator() raises:
    assert_fraction(
        Fraction(355, 113).limit_denominator(BigInt(100)), "311", "99"
    )
    assert_fraction(
        Fraction(-355, 113).limit_denominator(BigInt(100)), "-311", "99"
    )
    assert_fraction(Fraction(1, 3).limit_denominator(BigInt(10)), "1", "3")
    with assert_raises(contains="at least 1"):
        _ = Fraction(1, 3).limit_denominator(BigInt(0))


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
