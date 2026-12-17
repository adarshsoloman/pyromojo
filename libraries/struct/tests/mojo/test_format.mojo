"""Native format parser, layout, pack/unpack, and error-contract tests."""

from std.collections import List
from std.sys.info import Endian
from std.testing import TestSuite, assert_equal, assert_raises, assert_true

from mojo_struct import (
    FieldSpec,
    StructFormat,
    StructValue,
    calcsize,
    iter_unpack,
    pack,
    pack_into,
    unpack,
    unpack_from,
)

from test_support import assert_hex, bytes_from_hex


def _empty_values() -> List[StructValue]:
    return List[StructValue]()


def test_calcsize_supported_formats() raises:
    assert_equal(calcsize(""), 0)
    assert_equal(calcsize("   "), 0)
    assert_equal(calcsize(">"), 0)
    assert_equal(calcsize("= "), 0)
    assert_equal(calcsize("> i"), 4)
    assert_equal(calcsize(">i  "), 4)
    assert_equal(calcsize(">\ti"), 4)
    assert_equal(calcsize(">02i"), 8)
    assert_equal(calcsize(">b"), 1)
    assert_equal(calcsize(">B"), 1)
    assert_equal(calcsize(">h"), 2)
    assert_equal(calcsize(">H"), 2)
    assert_equal(calcsize(">i"), 4)
    assert_equal(calcsize(">I"), 4)
    assert_equal(calcsize(">l"), 4)
    assert_equal(calcsize(">L"), 4)
    assert_equal(calcsize(">q"), 8)
    assert_equal(calcsize(">Q"), 8)
    assert_equal(calcsize(">e"), 2)
    assert_equal(calcsize(">f"), 4)
    assert_equal(calcsize(">d"), 8)
    assert_equal(calcsize(">?"), 1)
    assert_equal(calcsize(">c"), 1)
    assert_equal(calcsize(">3c"), 3)
    assert_equal(calcsize(">s"), 1)
    assert_equal(calcsize(">p"), 1)
    assert_equal(calcsize(">2s"), 2)
    assert_equal(calcsize(">5p"), 5)
    assert_equal(calcsize(">3x"), 3)
    assert_equal(calcsize(">0x"), 0)
    assert_equal(calcsize(">0s"), 0)
    assert_equal(calcsize(">0p"), 0)
    assert_equal(calcsize(">0c"), 0)
    assert_equal(calcsize(">0i"), 0)
    assert_equal(calcsize("<bh"), 3)
    assert_equal(calcsize("<llh0l"), 10)
    assert_equal(calcsize("=llh0l"), 10)
    assert_equal(calcsize("<i i"), 8)
    assert_equal(calcsize("=h"), 2)
    assert_equal(calcsize("!h"), 2)
    assert_equal(calcsize(">100000000000s"), 100000000000)


def test_format_parser_errors() raises:
    with assert_raises(contains="format:"):
        _ = StructFormat("i")
    with assert_raises(contains="native '@'"):
        _ = StructFormat("@i")
    with assert_raises(contains="native '@'"):
        _ = StructFormat(" >i")
    with assert_raises(contains="deferred"):
        _ = StructFormat(">n")
    with assert_raises(contains="deferred"):
        _ = StructFormat(">N")
    with assert_raises(contains="deferred"):
        _ = StructFormat(">P")
    with assert_raises(contains="bad char"):
        _ = StructFormat(">z")
    with assert_raises(contains="bad char"):
        _ = StructFormat(">2 i")
    with assert_raises(contains="bad char"):
        _ = StructFormat(">\xc3\xa9")
    with assert_raises(contains="repeat count"):
        _ = StructFormat(">i0")
    with assert_raises(contains="repeat count"):
        _ = StructFormat(">0")
    with assert_raises(contains="repeat count"):
        _ = StructFormat(">i 2")
    with assert_raises(contains="size:"):
        _ = calcsize(">999999999999999999999i")
    with assert_raises(contains="size:"):
        _ = calcsize(">9223372036854775807i")
    with assert_raises(contains="size:"):
        _ = calcsize(">100000000000000000000000s")


def test_field_layout_and_format_metadata() raises:
    var compiled = StructFormat("<b3xH2s")
    assert_equal(compiled.format(), "<b3xH2s")
    assert_equal(compiled.size(), 8)
    var fields = compiled.fields()
    assert_equal(len(fields), 4)
    assert_equal(fields[0].symbol, 98)
    assert_equal(fields[0].count, 1)
    assert_equal(fields[0].offset, 0)
    assert_equal(fields[0].size, 1)
    assert_equal(fields[0].alignment, 1)
    assert_equal(fields[1].symbol, 120)
    assert_equal(fields[1].count, 3)
    assert_equal(fields[1].offset, 1)
    assert_equal(fields[1].size, 3)
    assert_equal(fields[2].symbol, 72)
    assert_equal(fields[2].count, 1)
    assert_equal(fields[2].offset, 4)
    assert_equal(fields[2].size, 2)
    assert_equal(fields[3].symbol, 115)
    assert_equal(fields[3].count, 2)
    assert_equal(fields[3].offset, 6)
    assert_equal(fields[3].size, 2)

    # fields() returns an independent copy
    fields[0].offset = 99
    var again = compiled.fields()
    assert_equal(again[0].offset, 0)

    var copied = compiled.copy()
    assert_equal(copied.format(), compiled.format())
    assert_equal(copied.size(), compiled.size())
    var moved = copied^
    assert_equal(moved.size(), 8)
    assert_equal(moved.format(), "<b3xH2s")


def test_integer_pack_unpack_all_widths() raises:
    var values = List[StructValue]()
    values.append(StructValue.from_int(-128))
    values.append(StructValue.from_uint(255))
    values.append(StructValue.from_int(-32768))
    values.append(StructValue.from_uint(65535))
    values.append(StructValue.from_int(-2147483648))
    values.append(StructValue.from_uint(4294967295))
    values.append(StructValue.from_int(-2147483648))
    values.append(StructValue.from_uint(4294967295))
    values.append(StructValue.from_int(Int64.MIN))
    values.append(StructValue.from_uint(UInt64.MAX))

    var compiled = StructFormat(">bBhHiIlLqQ")
    assert_equal(compiled.size(), 38)
    var encoded = compiled.pack(Span(values))
    var decoded = compiled.unpack(Span(encoded))
    assert_equal(len(decoded), 10)
    assert_equal(decoded[0].as_int(), -128)
    assert_equal(decoded[1].as_uint(), 255)
    assert_equal(decoded[2].as_int(), -32768)
    assert_equal(decoded[3].as_uint(), 65535)
    assert_equal(decoded[4].as_int(), -2147483648)
    assert_equal(decoded[5].as_uint(), 4294967295)
    assert_equal(decoded[6].as_int(), -2147483648)
    assert_equal(decoded[7].as_uint(), 4294967295)
    assert_equal(decoded[8].as_int(), Int64.MIN)
    assert_equal(decoded[9].as_uint(), UInt64.MAX)



def test_endian_prefixes_and_repeated_values() raises:
    var values = List[StructValue]()
    values.append(StructValue.from_int(0x1234))
    var big = pack(">h", Span(values))
    var network = pack("!h", Span(values))
    var little = pack("<h", Span(values))
    var native = pack("=h", Span(values))
    assert_hex(Span(big), "1234")
    assert_hex(Span(network), "1234")
    assert_hex(Span(little), "3412")
    if Endian.native() == Endian.little:
        assert_hex(Span(native), "3412")
    else:
        assert_hex(Span(native), "1234")

    var repeated = List[StructValue]()
    repeated.append(StructValue.from_int(1))
    repeated.append(StructValue.from_int(2))
    repeated.append(StructValue.from_int(3))
    var encoded = pack(">3i", Span(repeated))
    assert_equal(len(encoded), 12)
    var decoded = unpack(">3i", Span(encoded))
    assert_equal(len(decoded), 3)
    assert_equal(decoded[0].as_int(), 1)
    assert_equal(decoded[1].as_int(), 2)
    assert_equal(decoded[2].as_int(), 3)
    assert_equal(len(pack(">0i", Span(_empty_values()))), 0)


def test_integer_range_and_kind_errors() raises:
    var bad = List[StructValue]()
    bad.append(StructValue.from_int(128))
    with assert_raises(contains="value:"):
        _ = pack(">b", Span(bad))
    bad[0] = StructValue.from_int(-129)
    with assert_raises(contains="'b' format requires"):
        _ = pack(">b", Span(bad))
    bad[0] = StructValue.from_uint(256)
    with assert_raises(contains="'B' format requires"):
        _ = pack(">B", Span(bad))
    bad[0] = StructValue.from_uint(65536)
    with assert_raises(contains="'H' format requires"):
        _ = pack(">H", Span(bad))
    bad[0] = StructValue.from_uint(4294967296)
    with assert_raises(contains="'I' format requires"):
        _ = pack(">I", Span(bad))
    bad[0] = StructValue.from_uint(1)
    with assert_raises(contains="expected signed integer"):
        _ = pack(">b", Span(bad))
    bad[0] = StructValue.from_int(1)
    with assert_raises(contains="expected unsigned integer"):
        _ = pack(">B", Span(bad))
    with assert_raises(contains="pack expected 1 values, got 0"):
        _ = pack(">i", Span(_empty_values()))
    var two = List[StructValue]()
    two.append(StructValue.from_int(1))
    two.append(StructValue.from_int(2))
    with assert_raises(contains="pack expected 1 values, got 2"):
        _ = pack(">i", Span(two))


def test_char_string_and_pascal_fields() raises:
    var chars = List[StructValue]()
    chars.append(StructValue.from_bytes(Span(bytes_from_hex("41"))))
    chars.append(StructValue.from_bytes(Span(bytes_from_hex("42"))))
    chars.append(StructValue.from_bytes(Span(bytes_from_hex("43"))))
    var encoded_chars = pack(">3c", Span(chars))
    assert_hex(Span(encoded_chars), "414243")
    var decoded_chars = unpack(">3c", Span(encoded_chars))
    assert_equal(len(decoded_chars), 3)
    assert_hex(Span(decoded_chars[0].bytes_value), "41")
    assert_hex(Span(decoded_chars[2].bytes_value), "43")
    var bad_char = List[StructValue]()
    bad_char.append(StructValue.from_bytes(Span(bytes_from_hex("4142"))))
    with assert_raises(contains="'c' format requires a 1-byte value"):
        _ = pack(">c", Span(bad_char))

    var text = List[StructValue]()
    text.append(StructValue.from_bytes(Span(bytes_from_hex("6162"))))
    assert_hex(Span(pack(">4s", Span(text))), "61620000")
    assert_hex(Span(pack(">2s", Span(text))), "6162")
    assert_hex(Span(pack(">0s", Span(text))), "")
    var unpacked_s = unpack(">4s", Span(bytes_from_hex("61620000")))
    assert_equal(len(unpacked_s), 1)
    assert_hex(Span(unpacked_s[0].bytes_value), "61620000")
    var unpacked_zero_s = unpack(">0s", Span(_empty_bytes()))
    assert_equal(len(unpacked_zero_s), 1)
    assert_equal(len(unpacked_zero_s[0].bytes_value), 0)

    assert_hex(Span(pack(">p", Span(text))), "00")
    assert_hex(Span(pack(">2p", Span(text))), "0161")
    assert_hex(Span(pack(">5p", Span(text))), "0261620000")
    assert_hex(Span(pack(">0p", Span(text))), "")
    var unpacked_p = unpack(">5p", Span(bytes_from_hex("ff61626364")))
    assert_hex(Span(unpacked_p[0].bytes_value), "61626364")
    var unpacked_zero_p = unpack(">0p", Span(_empty_bytes()))
    assert_equal(len(unpacked_zero_p), 1)
    assert_equal(len(unpacked_zero_p[0].bytes_value), 0)
    var long_p = List[StructValue]()
    var big_text = List[UInt8](capacity=300)
    for _ in range(300):
        big_text.append(97)
    long_p.append(StructValue.from_bytes(Span(big_text)))
    var long_encoded = pack(">300p", Span(long_p))
    assert_equal(len(long_encoded), 300)
    assert_equal(long_encoded[0], 255)
    assert_equal(long_encoded[299], 97)
    var long_decoded = unpack(">300p", Span(long_encoded))
    assert_equal(len(long_decoded[0].bytes_value), 255)


def _empty_bytes() -> List[UInt8]:
    return List[UInt8]()


def test_bool_and_float_fields() raises:
    var flags = List[StructValue]()
    flags.append(StructValue.from_bool(True))
    flags.append(StructValue.from_bool(False))
    flags.append(StructValue.from_bool(True))
    assert_hex(Span(pack(">3?", Span(flags))), "010001")
    var decoded_flags = unpack(">3?", Span(bytes_from_hex("0200ff")))
    assert_equal(decoded_flags[0].as_bool(), True)
    assert_equal(decoded_flags[1].as_bool(), False)
    assert_equal(decoded_flags[2].as_bool(), True)

    var floats = List[StructValue]()
    floats.append(StructValue.from_float(1.0))
    floats.append(StructValue.from_float(0.1))
    floats.append(StructValue.from_float(-0.0))
    assert_hex(Span(pack(">efd", Span(floats))), "3c003dcccccd8000000000000000")
    assert_hex(Span(pack("<efd", Span(floats))), "003ccdcccc3d0000000000000080")
    var encoded_floats = pack(">efd", Span(floats))
    var decoded_floats = unpack(">efd", Span(encoded_floats))
    assert_equal(decoded_floats[0].as_float(), 1.0)
    assert_equal(
        UInt64(decoded_floats[1].as_float().to_bits()),
        UInt64(Float64(Float32(0.1)).to_bits()),
    )
    assert_equal(
        UInt64(decoded_floats[2].as_float().to_bits()),
        UInt64(0x8000000000000000),
    )

    var overflow_e = List[StructValue]()
    overflow_e.append(StructValue.from_float(65520.0))
    with assert_raises(contains="e format"):
        _ = pack(">e", Span(overflow_e))
    var overflow_f = List[StructValue]()
    overflow_f.append(StructValue.from_float(3.4028235677973366e38))
    with assert_raises(contains="f format"):
        _ = pack(">f", Span(overflow_f))

    var special = unpack(">e", Span(bytes_from_hex("7c00")))
    assert_equal(
        UInt64(special[0].as_float().to_bits()),
        UInt64(0x7FF0000000000000),
    )
    var neg_inf = unpack(">e", Span(bytes_from_hex("fc00")))
    assert_equal(
        UInt64(neg_inf[0].as_float().to_bits()),
        UInt64(0xFFF0000000000000),
    )


def test_padding_field() raises:
    var values = List[StructValue]()
    values.append(StructValue.from_int(1))
    values.append(StructValue.from_int(2))
    var encoded = pack(">i3xi", Span(values))
    assert_hex(Span(encoded), "0000000100000000000002")
    var decoded = unpack(">i3xi", Span(encoded))
    assert_equal(len(decoded), 2)
    assert_equal(decoded[0].as_int(), 1)
    assert_equal(decoded[1].as_int(), 2)
    var pad_only = unpack(">3x", Span(bytes_from_hex("000000")))
    assert_equal(len(pad_only), 0)


def test_pack_into_and_unpack_from() raises:
    var buffer = List[UInt8](capacity=12)
    buffer.resize(12, 0)
    for index in range(12):
        buffer[index] = 0xAA
    var span = Span[mut=True](buffer)
    var values = List[StructValue]()
    values.append(StructValue.from_int(0x1234))
    pack_into(">h", span, 2, Span(values))
    assert_hex(Span(buffer), "aaaa1234aaaaaaaaaaaaaaaa")
    var decoded = unpack_from(">h", Span(buffer), 2)
    assert_equal(decoded[0].as_int(), 0x1234)

    # padding zeros are written by pack_into
    var pad_buffer = List[UInt8](capacity=2)
    pad_buffer.resize(2, 0xFF)
    var pad_span = Span[mut=True](pad_buffer)
    pack_into(">2x", pad_span, 0, Span(_empty_values()))
    assert_hex(Span(pad_buffer), "0000")

    # failed validation must not mutate the destination
    var untouched = List[UInt8](capacity=4)
    untouched.resize(4, 0xAA)
    var untouched_span = Span[mut=True](untouched)
    var bad_values = List[StructValue]()
    bad_values.append(StructValue.from_int(300))
    with assert_raises(contains="value:"):
        pack_into(">b", untouched_span, 0, Span(bad_values))
    assert_hex(Span(untouched), "aaaaaaaa")
    with assert_raises(contains="value:"):
        pack_into(">h", untouched_span, 0, Span(_empty_values()))
    assert_hex(Span(untouched), "aaaaaaaa")

    with assert_raises(contains="offset:"):
        pack_into(">h", untouched_span, -1, Span(values))
    with assert_raises(contains="buffer:"):
        pack_into(">h", untouched_span, 3, Span(values))
    with assert_raises(contains="offset:"):
        _ = unpack_from(">h", Span(buffer), -1)
    with assert_raises(contains="buffer:"):
        _ = unpack_from(">h", Span(buffer), 11)
    with assert_raises(contains="buffer:"):
        _ = unpack(">h", Span(bytes_from_hex("00")))
    with assert_raises(contains="buffer:"):
        _ = unpack(">h", Span(bytes_from_hex("000000")))


def test_zero_pascal_pack_into_and_unpack_from() raises:
    var buffer = List[UInt8](capacity=4)
    buffer.resize(4, 0xAA)
    var span = Span[mut=True](buffer)
    var empty_payload = _empty_bytes()
    var values = List[StructValue]()
    values.append(StructValue.from_bytes(Span(empty_payload)))

    # 0p has total size 0: pack_into writes no bytes and unpack_from returns
    # one empty bytes value without writing or reading a length byte.
    pack_into(">0p", span, 1, Span(values))
    assert_hex(Span(buffer), "aaaaaaaa")
    var decoded = unpack_from(">0p", Span(buffer), 2)
    assert_equal(len(decoded), 1)
    assert_equal(len(decoded[0].bytes_value), 0)

    var compiled = StructFormat(">0p")
    compiled.pack_into(span, 0, Span(values))
    assert_hex(Span(buffer), "aaaaaaaa")
    var decoded_compiled = compiled.unpack_from(Span(buffer), 4)
    assert_equal(len(decoded_compiled), 1)
    assert_equal(len(decoded_compiled[0].bytes_value), 0)


def test_empty_and_zero_size_formats() raises:
    var empty_bytes = List[UInt8]()
    var empty = Span(empty_bytes)
    var empty_values = List[StructValue]()
    assert_equal(len(pack("", Span(empty_values))), 0)
    assert_equal(len(unpack("", empty)), 0)
    assert_equal(len(unpack("   ", empty)), 0)
    assert_equal(len(unpack(">0i", Span(empty_bytes))), 0)
    var zero_s = unpack(">0s", empty)
    assert_equal(len(zero_s), 1)
    assert_equal(len(zero_s[0].bytes_value), 0)
    with assert_raises(contains="buffer:"):
        _ = unpack("", Span(bytes_from_hex("00")))


def test_iter_unpack_behavior() raises:
    var buffer = bytes_from_hex("000100020003")
    var records = iter_unpack(">h", Span(buffer))
    assert_equal(len(records), 3)
    assert_equal(records[0][0].as_int(), 1)
    assert_equal(records[1][0].as_int(), 2)
    assert_equal(records[2][0].as_int(), 3)
    var none = iter_unpack(">h", Span(_empty_bytes()))
    assert_equal(len(none), 0)
    with assert_raises(contains="multiple"):
        _ = iter_unpack(">h", Span(bytes_from_hex("000100")))
    with assert_raises(contains="length 0"):
        _ = iter_unpack(">0s", Span(_empty_bytes()))
    with assert_raises(contains="length 0"):
        _ = iter_unpack("", Span(_empty_bytes()))


def test_pack_allocation_guard() raises:
    var values = List[StructValue]()
    values.append(StructValue.from_bytes(Span(_empty_bytes())))
    with assert_raises(contains="allocation limit"):
        _ = pack(">2000000000s", Span(values))


def test_large_values_roundtrip() raises:
    var buffer = List[UInt8](capacity=1024)
    for index in range(1024):
        buffer.append(UInt8(index & 0xFF))
    var values = List[StructValue]()
    values.append(StructValue.from_bytes(Span(buffer)))
    var encoded = pack(">1024s", Span(values))
    assert_equal(len(encoded), 1024)
    var decoded = unpack(">1024s", Span(encoded))
    assert_equal(len(decoded), 1)
    assert_equal(len(decoded[0].bytes_value), 1024)
    for index in range(1024):
        assert_equal(decoded[0].bytes_value[index], buffer[index])


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
