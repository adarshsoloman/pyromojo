"""Native Mojo Base64 encoding and decoding."""

from std.collections import List

from mojo_base64.common import allocate_output, checked_output_mul, ceil_div
from mojo_base64.tables import B64_ALPHABET, B64_DECODE


struct B64EncodeOptions(Copyable, Movable, ImplicitlyCopyable):
    """Options for Base64 encoding (standard alphabet by default)."""

    var has_altchars: Bool
    var alt0: UInt8
    var alt1: UInt8

    def __init__(out self):
        self.has_altchars = False
        self.alt0 = 0
        self.alt1 = 0

    @staticmethod
    def with_altchars(altchars: Span[UInt8, _]) raises -> Self:
        if len(altchars) != 2:
            raise Error("value: altchars must have length 2")
        var options = Self()
        options.has_altchars = True
        options.alt0 = altchars[0]
        options.alt1 = altchars[1]
        return options^


struct B64DecodeOptions(Copyable, Movable, ImplicitlyCopyable):
    """Options for Base64 decoding (permissive standard alphabet by default)."""

    var validate: Bool
    var has_altchars: Bool
    var alt0: UInt8
    var alt1: UInt8

    def __init__(out self):
        self.validate = False
        self.has_altchars = False
        self.alt0 = 0
        self.alt1 = 0

    @staticmethod
    def with_altchars(altchars: Span[UInt8, _]) raises -> Self:
        if len(altchars) != 2:
            raise Error("value: altchars must have length 2")
        var options = Self()
        options.has_altchars = True
        options.alt0 = altchars[0]
        options.alt1 = altchars[1]
        return options^

    @staticmethod
    def with_validate(validate: Bool) -> Self:
        var options = Self()
        options.validate = validate
        return options^


def _wire_value(
    value: UInt32, has_altchars: Bool, alt0: UInt8, alt1: UInt8
) -> UInt8:
    if has_altchars:
        if value == 62:
            return alt0
        if value == 63:
            return alt1
    return B64_ALPHABET[Int(value)]


def _b64_char(value: Int) -> UInt8:
    """Map a Base64 digit 0..63 to its standard ASCII alphabet byte."""
    var code = (
        (value + 65)
        if value < 26
        else (
            (value + 71)
            if value < 52
            else ((value - 4) if value < 62 else (43 if value == 62 else 47))
        )
    )
    return UInt8(code)


def _b64encode_append(
    mut out: List[UInt8],
    data: Span[UInt8, _],
    has_altchars: Bool,
    alt0: UInt8,
    alt1: UInt8,
):
    """Append Base64 output for ``data`` without allocating a temporary list."""
    var length = len(data)
    var offset = 0
    if not has_altchars:
        while offset + 3 <= length:
            var b0 = UInt32(data[offset])
            var b1 = UInt32(data[offset + 1])
            var b2 = UInt32(data[offset + 2])
            out.append(_b64_char(Int(b0 >> 2)))
            out.append(_b64_char(Int(((b0 & 3) << 4) | (b1 >> 4))))
            out.append(_b64_char(Int(((b1 & 15) << 2) | (b2 >> 6))))
            out.append(_b64_char(Int(b2 & 63)))
            offset += 3
        var remaining = length - offset
        if remaining == 1:
            var b0 = UInt32(data[offset])
            out.append(_b64_char(Int(b0 >> 2)))
            out.append(_b64_char(Int((b0 & 3) << 4)))
            out.append(61)
            out.append(61)
        elif remaining == 2:
            var b0 = UInt32(data[offset])
            var b1 = UInt32(data[offset + 1])
            out.append(_b64_char(Int(b0 >> 2)))
            out.append(_b64_char(Int(((b0 & 3) << 4) | (b1 >> 4))))
            out.append(_b64_char(Int((b1 & 15) << 2)))
            out.append(61)
        return

    while offset + 3 <= length:
        var b0 = UInt32(data[offset])
        var b1 = UInt32(data[offset + 1])
        var b2 = UInt32(data[offset + 2])
        out.append(_wire_value(b0 >> 2, True, alt0, alt1))
        out.append(
            _wire_value(((b0 & 3) << 4) | (b1 >> 4), True, alt0, alt1)
        )
        out.append(
            _wire_value(((b1 & 15) << 2) | (b2 >> 6), True, alt0, alt1)
        )
        out.append(_wire_value(b2 & 63, True, alt0, alt1))
        offset += 3
    var remaining = length - offset
    if remaining == 1:
        var b0 = UInt32(data[offset])
        out.append(_wire_value(b0 >> 2, True, alt0, alt1))
        out.append(_wire_value((b0 & 3) << 4, True, alt0, alt1))
        out.append(61)
        out.append(61)
    elif remaining == 2:
        var b0 = UInt32(data[offset])
        var b1 = UInt32(data[offset + 1])
        out.append(_wire_value(b0 >> 2, True, alt0, alt1))
        out.append(_wire_value(((b0 & 3) << 4) | (b1 >> 4), True, alt0, alt1))
        out.append(_wire_value((b1 & 15) << 2, True, alt0, alt1))
        out.append(61)


def _b64encode_with(
    data: Span[UInt8, _], has_altchars: Bool, alt0: UInt8, alt1: UInt8
) raises -> List[UInt8]:
    var length = len(data)
    var groups = ceil_div(length, 3)
    var out = allocate_output(checked_output_mul(groups, 4))
    _b64encode_append(out, data, has_altchars, alt0, alt1)
    return out^


def _translate_alt(
    byte: UInt8, has_altchars: Bool, alt0: UInt8, alt1: UInt8
) -> UInt8:
    # Match bytes.maketrans last-write-wins when altchars overlap.
    if not has_altchars:
        return byte
    if byte == alt1:
        return 47  # '/'
    if byte == alt0:
        return 43  # '+'
    return byte


def _b64_value_fast(byte: UInt8) -> Int:
    """Map an ASCII byte to a Base64 digit without a lookup table."""
    var b = Int(byte)
    var upper = b & 0xDF
    var is_alpha = upper >= 65 and upper <= 90
    var is_digit = b >= 48 and b <= 57
    var alpha_value = (b - 71) if b >= 97 else (b - 65)
    var value = alpha_value if is_alpha else ((b + 4) if is_digit else -1)
    value = 62 if b == 43 else value
    value = 63 if b == 47 else value
    return value


def _alt_decode_value(byte: UInt8, alt0: UInt8, alt1: UInt8) -> Int:
    var value = _b64_value_fast(byte)
    if value >= 0:
        return value
    if byte == alt1:
        return 63
    if byte == alt0:
        return 62
    return -1


def _b64decode_scalar(
    data: Span[UInt8, _],
    has_altchars: Bool,
    alt0: UInt8,
    alt1: UInt8,
    validate: Bool,
) raises -> List[UInt8]:
    var length = len(data)
    var capacity = checked_output_mul(ceil_div(length, 4), 3)
    var out = allocate_output(capacity)

    if validate and length > 0:
        if _translate_alt(data[0], has_altchars, alt0, alt1) == 61:
            raise Error("padding: leading padding not allowed")

    var quad_pos = 0
    var leftchar: UInt8 = 0
    var pads = 0
    var padding_started = False

    for index in range(length):
        var byte = _translate_alt(data[index], has_altchars, alt0, alt1)

        if byte == 61:  # '='
            padding_started = True
            pads += 1
            if quad_pos >= 2 and quad_pos + pads >= 4:
                if validate and index + 1 < length:
                    raise Error("padding: excess data after padding")
                return out^
            continue

        var value = Int(B64_DECODE[Int(byte)])
        if value < 0:
            if validate:
                raise Error("alphabet: only base64 data is allowed")
            continue

        if validate and padding_started:
            raise Error("padding: discontinuous padding not allowed")
        pads = 0

        if quad_pos == 0:
            quad_pos = 1
            leftchar = UInt8(value)
        elif quad_pos == 1:
            quad_pos = 2
            out.append(UInt8((UInt32(leftchar) << 2) | (UInt32(value) >> 4)))
            leftchar = UInt8(value & 0x0F)
        elif quad_pos == 2:
            quad_pos = 3
            out.append(UInt8((UInt32(leftchar) << 4) | (UInt32(value) >> 2)))
            leftchar = UInt8(value & 0x03)
        else:
            quad_pos = 0
            out.append(UInt8((UInt32(leftchar) << 6) | UInt32(value)))
            leftchar = 0

    if quad_pos != 0:
        if quad_pos == 1:
            raise Error(
                "length: invalid base64-encoded string: number of data "
                "characters cannot be 1 more than a multiple of 4"
            )
        raise Error("padding: incorrect padding")
    return out^


def _fast_path_allowed(has_altchars: Bool, alt0: UInt8, alt1: UInt8) -> Bool:
    if not has_altchars:
        return True
    if alt0 == alt1 or alt0 == 61 or alt1 == 61:
        return False
    return Int(B64_DECODE[Int(alt0)]) < 0 and Int(B64_DECODE[Int(alt1)]) < 0


def _b64_permissive_fast(
    data: Span[UInt8, _], mut out: List[UInt8]
) -> Bool:
    """Streaming permissive decode for standard Base64; False falls back."""
    var phase = 0
    var v0 = 0
    var v1 = 0
    var v2 = 0
    var pad_pending = 0
    for index in range(len(data)):
        var b = Int(data[index])
        if b == 61:
            if phase == 3:
                return True
            if phase == 2:
                if pad_pending == 1:
                    return True
                pad_pending = 1
                continue
            return False
        var value = _b64_value_fast(UInt8(b))
        if value < 0:
            continue
        if pad_pending != 0:
            return False
        if phase == 0:
            v0 = value
            phase = 1
        elif phase == 1:
            out.append(UInt8((v0 << 2) | (value >> 4)))
            v1 = value & 15
            phase = 2
        elif phase == 2:
            out.append(UInt8((v1 << 4) | (value >> 2)))
            v2 = value & 3
            phase = 3
        else:
            out.append(UInt8((v2 << 6) | value))
            phase = 0
    return phase == 0


def _b64decode_with(
    data: Span[UInt8, _],
    has_altchars: Bool,
    alt0: UInt8,
    alt1: UInt8,
    validate: Bool,
) raises -> List[UInt8]:
    var length = len(data)
    if length % 4 == 0 and _fast_path_allowed(has_altchars, alt0, alt1):
        var quads = length // 4
        var out = allocate_output(checked_output_mul(quads, 3))
        var ok = True
        if not has_altchars:
            for quad in range(quads):
                var base = quad * 4
                var b0 = data[base]
                var b1 = data[base + 1]
                var b2 = data[base + 2]
                var b3 = data[base + 3]
                if quad == quads - 1:
                    if b2 == 61 and b3 == 61:
                        var v0 = _b64_value_fast(b0)
                        var v1 = _b64_value_fast(b1)
                        if v0 < 0 or v1 < 0:
                            ok = False
                            break
                        out.append(UInt8((v0 << 2) | (v1 >> 4)))
                        return out^
                    if b3 == 61:
                        var v0 = _b64_value_fast(b0)
                        var v1 = _b64_value_fast(b1)
                        var v2 = _b64_value_fast(b2)
                        if v0 < 0 or v1 < 0 or v2 < 0:
                            ok = False
                            break
                        out.append(UInt8((v0 << 2) | (v1 >> 4)))
                        out.append(UInt8(((v1 & 15) << 4) | (v2 >> 2)))
                        return out^
                var v0 = _b64_value_fast(b0)
                var v1 = _b64_value_fast(b1)
                var v2 = _b64_value_fast(b2)
                var v3 = _b64_value_fast(b3)
                if (v0 | v1 | v2 | v3) < 0:
                    ok = False
                    break
                out.append(UInt8((v0 << 2) | (v1 >> 4)))
                out.append(UInt8(((v1 & 15) << 4) | (v2 >> 2)))
                out.append(UInt8(((v2 & 3) << 6) | v3))
            if ok:
                return out^
        else:
            for quad in range(quads):
                var base = quad * 4
                var b0 = data[base]
                var b1 = data[base + 1]
                var b2 = data[base + 2]
                var b3 = data[base + 3]
                if quad == quads - 1:
                    if b2 == 61 and b3 == 61:
                        var v0 = _alt_decode_value(b0, alt0, alt1)
                        var v1 = _alt_decode_value(b1, alt0, alt1)
                        if v0 < 0 or v1 < 0:
                            ok = False
                            break
                        out.append(UInt8((v0 << 2) | (v1 >> 4)))
                        return out^
                    if b3 == 61:
                        var v0 = _alt_decode_value(b0, alt0, alt1)
                        var v1 = _alt_decode_value(b1, alt0, alt1)
                        var v2 = _alt_decode_value(b2, alt0, alt1)
                        if v0 < 0 or v1 < 0 or v2 < 0:
                            ok = False
                            break
                        out.append(UInt8((v0 << 2) | (v1 >> 4)))
                        out.append(UInt8(((v1 & 15) << 4) | (v2 >> 2)))
                        return out^
                var v0 = _alt_decode_value(b0, alt0, alt1)
                var v1 = _alt_decode_value(b1, alt0, alt1)
                var v2 = _alt_decode_value(b2, alt0, alt1)
                var v3 = _alt_decode_value(b3, alt0, alt1)
                if (v0 | v1 | v2 | v3) < 0:
                    ok = False
                    break
                out.append(UInt8((v0 << 2) | (v1 >> 4)))
                out.append(UInt8(((v1 & 15) << 4) | (v2 >> 2)))
                out.append(UInt8(((v2 & 3) << 6) | v3))
            if ok:
                return out^
    if not has_altchars and not validate:
        var out = allocate_output(checked_output_mul(ceil_div(length, 4), 3))
        if _b64_permissive_fast(data, out):
            return out^
    return _b64decode_scalar(data, has_altchars, alt0, alt1, validate)


def b64encode(
    data: Span[UInt8, _], options: B64EncodeOptions = B64EncodeOptions()
) raises -> List[UInt8]:
    """Encode bytes with standard Base64 and optional alternative characters."""
    return _b64encode_with(data, options.has_altchars, options.alt0, options.alt1)


def b64decode(
    data: Span[UInt8, _], options: B64DecodeOptions = B64DecodeOptions()
) raises -> List[UInt8]:
    """Decode Base64 with optional alternative characters and strict mode."""
    return _b64decode_with(
        data,
        options.has_altchars,
        options.alt0,
        options.alt1,
        options.validate,
    )


def standard_b64encode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes with the standard Base64 alphabet."""
    return _b64encode_with(data, False, 0, 0)


def standard_b64decode(
    data: Span[UInt8, _], validate: Bool = False
) raises -> List[UInt8]:
    """Decode bytes with the standard Base64 alphabet."""
    return _b64decode_with(data, False, 0, 0, validate)


def urlsafe_b64encode(data: Span[UInt8, _]) raises -> List[UInt8]:
    """Encode bytes with the URL- and filesystem-safe Base64 alphabet."""
    return _b64encode_with(data, True, 45, 95)  # '-' and '_'


def urlsafe_b64decode(
    data: Span[UInt8, _], validate: Bool = False
) raises -> List[UInt8]:
    """Decode URLsafe Base64; standard '+'/'/' characters remain accepted."""
    return _b64decode_with(data, True, 45, 95, validate)  # '-' and '_'
