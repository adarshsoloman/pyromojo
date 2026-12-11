"""Exact rational arithmetic backed by Decimo's arbitrary-precision integers."""

from decimo import BigInt, Rational
from std.io import Writer
from std.memory import bitcast


def _abs(value: BigInt) -> BigInt:
    if value < 0:
        return -value
    return value.copy()


def _gcd(lhs: BigInt, rhs: BigInt) raises -> BigInt:
    var a = _abs(lhs)
    var b = _abs(rhs)
    while b != 0:
        var remainder = a % b
        a = b^
        b = remainder^
    return a^


def _normalize(
    numerator: BigInt, denominator: BigInt
) raises -> Tuple[BigInt, BigInt]:
    if denominator == 0:
        raise Error("Fraction denominator cannot be zero")
    var n = numerator.copy()
    var d = denominator.copy()
    if d < 0:
        n = -n
        d = -d
    if n == 0:
        return (BigInt(0), BigInt(1))
    var divisor = _gcd(n, d)
    return (n // divisor, d // divisor)


def _pow2(exponent: Int64) raises -> BigInt:
    if exponent < 0:
        raise Error("internal binary exponent must be non-negative")
    var result = BigInt(1)
    for _ in range(exponent):
        result *= 2
    return result^


def _pow_bigint(base_value: BigInt, exponent: BigInt) raises -> BigInt:
    if exponent < 0:
        raise Error("internal integer exponent must be non-negative")
    var result = BigInt(1)
    var base = base_value.copy()
    var remaining = exponent.copy()
    while remaining > 0:
        if remaining % 2 != 0:
            result *= base
        remaining = remaining // 2
        if remaining > 0:
            var squared = base * base.copy()
            base = squared^
    return result^


def _pow10(exponent: BigInt) raises -> BigInt:
    if exponent < 0 or exponent > 10000:
        raise Error("decimal power scale exceeds supported limit (10000)")
    return _pow_bigint(BigInt(10), exponent)


def _parse_string(value: String) raises -> Tuple[BigInt, BigInt]:
    var slash = -1
    var decimal_point = -1
    var exponent_marker = -1
    for index in range(value.byte_length()):
        var char = value[byte=index]
        if char == "/":
            if slash >= 0 or decimal_point >= 0 or exponent_marker >= 0:
                raise Error("invalid Fraction string")
            slash = index
        elif char == ".":
            if decimal_point >= 0 or slash >= 0 or exponent_marker >= 0:
                raise Error("invalid Fraction string")
            decimal_point = index
        elif char == "e" or char == "E":
            if exponent_marker >= 0 or slash >= 0:
                raise Error("invalid Fraction string")
            exponent_marker = index

    if slash >= 0:
        var numerator_text = String(value[byte=0:slash])
        var denominator_text = String(
            value[byte = slash + 1 : value.byte_length()]
        )
        if (
            numerator_text.byte_length() == 0
            or denominator_text.byte_length() == 0
        ):
            raise Error("invalid Fraction string")
        var numerator = BigInt(numerator_text)
        var denominator = BigInt(denominator_text)
        return _normalize(numerator, denominator)

    var mantissa_end = value.byte_length()
    var exponent = BigInt(0)
    if exponent_marker >= 0:
        mantissa_end = exponent_marker
        var exponent_text = String(
            value[byte = exponent_marker + 1 : value.byte_length()]
        )
        if exponent_text.byte_length() == 0:
            raise Error("invalid Fraction string")
        if exponent_text.byte_length() == 1 and (
            exponent_text[byte=0] == "+" or exponent_text[byte=0] == "-"
        ):
            raise Error("invalid Fraction string")
        exponent = BigInt(exponent_text)
        if exponent < -10000 or exponent > 10000:
            raise Error(
                "decimal exponent magnitude exceeds supported limit (10000)"
            )

    var sign_prefix = ""
    var digit_start = 0
    if value.byte_length() > 0 and (
        value[byte=0] == "-" or value[byte=0] == "+"
    ):
        sign_prefix = String(value[byte=0:1])
        digit_start = 1

    var point = decimal_point
    if point < 0 or point > mantissa_end:
        point = mantissa_end
    var whole = String(value[byte=digit_start:point])
    var fractional = ""
    if decimal_point >= 0:
        fractional = String(value[byte = decimal_point + 1 : mantissa_end])
    if whole.byte_length() == 0 and fractional.byte_length() == 0:
        raise Error("invalid Fraction string")
    if whole.byte_length() == 0:
        whole = "0"
    var digits = sign_prefix + whole + fractional
    var numerator = BigInt(digits)
    var scale = BigInt(fractional.byte_length()) - exponent
    if scale > 0:
        return _normalize(numerator, _pow10(scale))
    if scale < 0:
        return _normalize(numerator * _pow10(-scale), BigInt(1))
    return _normalize(numerator, BigInt(1))


struct Fraction(Comparable, Copyable, Writable):
    """A reduced rational number with an always-positive denominator."""

    var _numerator: BigInt
    var _denominator: BigInt

    def __init__(out self):
        self._numerator = BigInt(0)
        self._denominator = BigInt(1)

    def __init__(out self, numerator: BigInt):
        self._numerator = numerator.copy()
        self._denominator = BigInt(1)

    def __init__(out self, numerator: BigInt, denominator: BigInt) raises:
        var normalized = _normalize(numerator, denominator)
        self._numerator = normalized[0].copy()
        self._denominator = normalized[1].copy()

    def __init__(out self, value: String) raises:
        var normalized = _parse_string(value)
        self._numerator = normalized[0].copy()
        self._denominator = normalized[1].copy()

    def __init__(out self, *, copy: Self):
        self._numerator = copy._numerator.copy()
        self._denominator = copy._denominator.copy()

    @staticmethod
    def _from_reduced(numerator: BigInt, denominator: BigInt) raises -> Self:
        """Build from a proven reduced pair, preserving owned BigInt values."""
        if denominator == 0:
            raise Error("Fraction denominator cannot be zero")
        if numerator == 0:
            return Self()
        var n = numerator.copy()
        var d = denominator.copy()
        if d < 0:
            n = -n
            d = -d
        var result = Self()
        result._numerator = n^
        result._denominator = d^
        return result^

    def numerator(self) -> BigInt:
        """Return an independent copy of the normalized numerator."""
        return self._numerator.copy()

    def denominator(self) -> BigInt:
        """Return an independent copy of the normalized denominator."""
        return self._denominator.copy()

    def as_integer_ratio(self) -> Tuple[BigInt, BigInt]:
        """Return independent copies of numerator and denominator."""
        return (self._numerator.copy(), self._denominator.copy())

    def is_integer(self) -> Bool:
        return self._denominator == 1

    @staticmethod
    def from_float(value: Float64) raises -> Self:
        """Construct the exact rational represented by a finite Float64."""
        var bits = bitcast[.uint64](value)
        var exponent_bits = (bits >> 52) & 0x7FF
        if exponent_bits == 0x7FF:
            raise Error("Fraction.from_float requires a finite value")
        var significand = bits & ((UInt64(1) << 52) - 1)
        var exponent: Int64
        if exponent_bits == 0:
            exponent = -1074
        else:
            significand |= UInt64(1) << 52
            exponent = Int64(exponent_bits) - 1023 - 52
        if significand == 0:
            return Self(0)
        var numerator = BigInt(significand)
        var denominator = BigInt(1)
        if exponent >= 0:
            numerator *= _pow2(exponent)
        else:
            denominator = _pow2(-exponent)
        if (bits >> 63) != 0:
            numerator = -numerator
        return Self(numerator, denominator)

    def __eq__(self, rhs: Self) -> Bool:
        return (
            self._numerator == rhs._numerator
            and self._denominator == rhs._denominator
        )

    def __lt__(self, rhs: Self) -> Bool:
        return (
            self._numerator * rhs._denominator
            < rhs._numerator * self._denominator
        )

    def __eq__(self, rhs: BigInt) -> Bool:
        return self._numerator == rhs * self._denominator

    def __ne__(self, rhs: BigInt) -> Bool:
        return self._numerator != rhs * self._denominator

    def __lt__(self, rhs: BigInt) -> Bool:
        return self._numerator < rhs * self._denominator

    def __le__(self, rhs: BigInt) -> Bool:
        return self._numerator <= rhs * self._denominator

    def __gt__(self, rhs: BigInt) -> Bool:
        return self._numerator > rhs * self._denominator

    def __ge__(self, rhs: BigInt) -> Bool:
        return self._numerator >= rhs * self._denominator

    def __add__(self, rhs: Self) raises -> Self:
        var common = _gcd(self._denominator, rhs._denominator)
        var left_scale = rhs._denominator // common
        var right_scale = self._denominator // common
        var numerator = (
            self._numerator * left_scale + rhs._numerator * right_scale
        )
        if numerator == 0:
            return Self()
        var denominator = self._denominator * left_scale
        # A common factor with the LCM denominator must divide `common`.
        var reduction = _gcd(numerator, common)
        return Self._from_reduced(
            numerator // reduction, denominator // reduction
        )

    def __sub__(self, rhs: Self) raises -> Self:
        var common = _gcd(self._denominator, rhs._denominator)
        var left_scale = rhs._denominator // common
        var right_scale = self._denominator // common
        var numerator = (
            self._numerator * left_scale - rhs._numerator * right_scale
        )
        if numerator == 0:
            return Self()
        var denominator = self._denominator * left_scale
        var reduction = _gcd(numerator, common)
        return Self._from_reduced(
            numerator // reduction, denominator // reduction
        )

    def __mul__(self, rhs: Self) raises -> Self:
        var cross_left = _gcd(self._numerator, rhs._denominator)
        var cross_right = _gcd(rhs._numerator, self._denominator)
        var numerator = (self._numerator // cross_left) * (
            rhs._numerator // cross_right
        )
        var denominator = (self._denominator // cross_right) * (
            rhs._denominator // cross_left
        )
        return Self._from_reduced(numerator, denominator)

    def __truediv__(self, rhs: Self) raises -> Self:
        if rhs._numerator == 0:
            raise Error("Fraction division by zero")
        var cross_left = _gcd(self._numerator, rhs._numerator)
        var cross_right = _gcd(rhs._denominator, self._denominator)
        var numerator = (self._numerator // cross_left) * (
            rhs._denominator // cross_right
        )
        var denominator = (self._denominator // cross_right) * (
            rhs._numerator // cross_left
        )
        return Self._from_reduced(numerator, denominator)

    def __floordiv__(self, rhs: Self) raises -> BigInt:
        if rhs._numerator == 0:
            raise Error("Fraction floor division by zero")
        var numerator = self._numerator * rhs._denominator
        var denominator = self._denominator * rhs._numerator
        return numerator // denominator

    def __mod__(self, rhs: Self) raises -> Self:
        var quotient = self // rhs
        return self - Self(quotient) * rhs

    def __divmod__(self, rhs: Self) raises -> Tuple[BigInt, Self]:
        var quotient = self // rhs
        var remainder = self - Self(quotient) * rhs
        return (quotient^, remainder^)

    def __pos__(self) -> Self:
        return Self(copy=self)

    def __neg__(self) raises -> Self:
        return Self(-self._numerator, self._denominator)

    def __abs__(self) raises -> Self:
        return Self(_abs(self._numerator), self._denominator)

    def __pow__(self, exponent: Int64) raises -> Self:
        if exponent == 0:
            return Self(1)
        var magnitude = BigInt(exponent)
        if exponent < 0:
            if self._numerator == 0:
                raise Error("zero cannot be raised to a negative power")
            magnitude = -magnitude
            return Self._from_reduced(
                _pow_bigint(self._denominator, magnitude),
                _pow_bigint(self._numerator, magnitude),
            )
        return Self._from_reduced(
            _pow_bigint(self._numerator, magnitude),
            _pow_bigint(self._denominator, magnitude),
        )

    def to_float(self) raises -> Float64:
        """Convert to Float64, rejecting overflow to a non-finite value."""
        var rational = Rational(
            self._numerator.copy(), self._denominator.copy(), raw=True
        )
        var result = rational.to_float()
        var exponent_bits = (bitcast[.uint64](result) >> 52) & 0x7FF
        if exponent_bits == 0x7FF:
            raise Error("Fraction Float64 conversion overflow")
        return result

    def to_int(self) raises -> BigInt:
        """Return the numerator divided by the denominator, truncated to zero.
        """
        if self._numerator < 0:
            return -((-self._numerator) // self._denominator)
        return self._numerator // self._denominator

    def floor(self) raises -> BigInt:
        """Return the mathematical floor as a BigInt."""
        return self._numerator // self._denominator

    def ceil(self) raises -> BigInt:
        """Return the mathematical ceiling as a BigInt."""
        var quotient = self._numerator // self._denominator
        if self._numerator % self._denominator != 0:
            quotient += 1
        return quotient^

    def round(self) raises -> BigInt:
        """Round to an integer using ties-to-even."""
        var quotient = self._numerator // self._denominator
        var remainder = self._numerator % self._denominator
        if remainder < 0:
            remainder = -remainder
        var twice = remainder * 2
        if twice > self._denominator:
            quotient += 1
        elif twice == self._denominator and quotient % 2 != 0:
            quotient += 1
        return quotient^

    def limit_denominator(self, max_denominator: BigInt) raises -> Self:
        """Return the nearest fraction with denominator at most max_denominator.
        """
        if max_denominator < 1:
            raise Error("max_denominator must be at least 1")
        if self._denominator <= max_denominator:
            return Self(copy=self)

        var sign = BigInt(1)
        var target_num = self._numerator.copy()
        if target_num < 0:
            sign = BigInt(-1)
            target_num = -target_num

        var p0 = BigInt(0)
        var q0 = BigInt(1)
        var p1 = BigInt(1)
        var q1 = BigInt(0)
        var n = target_num.copy()
        var d = self._denominator.copy()
        while True:
            var quotient = n // d
            var q2 = q0 + quotient * q1
            if q2 > max_denominator:
                break
            var p2 = p0 + quotient * p1
            p0 = p1.copy()
            q0 = q1.copy()
            p1 = p2^
            q1 = q2^
            var remainder = n % d
            if remainder == 0:
                return Self(sign * p1, q1)
            n = d.copy()
            d = remainder^

        var bound = (max_denominator - q0) // q1
        var bound_num = p0 + bound * p1
        var bound_den = q0 + bound * q1
        var distance1 = target_num * q1 - p1 * self._denominator
        var distance2 = target_num * bound_den - bound_num * self._denominator
        if distance1 < 0:
            distance1 = -distance1
        if distance2 < 0:
            distance2 = -distance2
        if distance1 * bound_den <= distance2 * q1:
            return Self(sign * p1, q1)
        return Self(sign * bound_num, bound_den)

    def to_string(self) -> String:
        var result = String(self._numerator)
        if self._denominator != 1:
            result = result + "/" + String(self._denominator)
        return result

    def __str__(self) -> String:
        return self.to_string()

    def __repr__(self) -> String:
        return (
            "Fraction("
            + String(self._numerator)
            + ", "
            + String(self._denominator)
            + ")"
        )

    def write_to[W: Writer](self, mut writer: W) raises:
        writer.write(String(self._numerator))
        if self._denominator != 1:
            writer.write("/")
            writer.write(String(self._denominator))

    def write_repr_to[W: Writer](self, mut writer: W) raises:
        writer.write("Fraction(")
        writer.write(String(self._numerator))
        writer.write(", ")
        writer.write(String(self._denominator))
        writer.write(")")
