"""Unicode classification, case folding, identifier, and UTF-8 helpers.

Tables live in ``unicode_tables.mojo`` and were generated from CPython
3.12.3 / Unicode 15.0.0 (see ``libraries/re/tools/gen_unicode_tables.py``).
All lookups are bounds-checked binary searches or linear scans over small
immutable tables.
"""

from std.collections import List
from std.utils import StaticTuple

from mojo_re.common import (
    ASCII,
    UNICODE,
    is_valid_scalar,
    parse_error,
    value_error,
)
from mojo_re.unicode_tables import (
    DIGIT_RANGES,
    EXTRA_FWD_PAIRS,
    EXTRA_INV_PAIRS,
    LINEBREAK_RANGES,
    LOWER_PAIRS,
    PREIMAGE_PAIRS,
    SPACE_RANGES,
    WORD_RANGES,
    XID_CONTINUE_RANGES,
    XID_START_RANGES,
)


def _range_table_contains(table: StaticTuple[Int, _], cp: Int) -> Bool:
    var count = len(table) // 2
    var lo = 0
    var hi = count
    while lo < hi:
        var mid = lo + (hi - lo) // 2
        var start = table[mid * 2]
        var end = table[mid * 2 + 1]
        if cp < start:
            hi = mid
        elif cp > end:
            lo = mid + 1
        else:
            return True
    return False


def _list_ranges_contains(ranges: List[Int], cp: Int) -> Bool:
    var i = 0
    var count = len(ranges) // 2
    while i < count:
        if cp >= ranges[i * 2] and cp <= ranges[i * 2 + 1]:
            return True
        i += 1
    return False


def is_decimal(cp: Int, ascii_mode: Bool) -> Bool:
    if ascii_mode:
        return cp >= 48 and cp <= 57
    return _range_table_contains(DIGIT_RANGES, cp)


def is_word(cp: Int, ascii_mode: Bool) -> Bool:
    if ascii_mode:
        return (
            (cp >= 48 and cp <= 57)
            or (cp >= 65 and cp <= 90)
            or (cp >= 97 and cp <= 122)
            or cp == 95
        )
    return _range_table_contains(WORD_RANGES, cp)


def is_space(cp: Int, ascii_mode: Bool) -> Bool:
    if ascii_mode:
        return (
            cp == 32
            or cp == 9
            or cp == 10
            or cp == 13
            or cp == 11
            or cp == 12
        )
    return _range_table_contains(SPACE_RANGES, cp)


def is_linebreak(cp: Int) -> Bool:
    return _range_table_contains(LINEBREAK_RANGES, cp)


def simple_lower(cp: Int) -> Int:
    """CPython _sre.unicode_tolower-equivalent simple lowercase mapping."""
    var count = len(LOWER_PAIRS) // 2
    var lo = 0
    var hi = count
    while lo < hi:
        var mid = lo + (hi - lo) // 2
        var key = LOWER_PAIRS[mid * 2]
        if cp < key:
            hi = mid
        elif cp > key:
            lo = mid + 1
        else:
            return LOWER_PAIRS[mid * 2 + 1]
    return cp


def ascii_lower(cp: Int) -> Int:
    if cp >= 65 and cp <= 90:
        return cp + 32
    return cp


def ascii_upper(cp: Int) -> Int:
    if cp >= 97 and cp <= 122:
        return cp - 32
    return cp


def _extra_forward_contains(key: Int, value: Int) -> Bool:
    var i = 0
    while i < len(EXTRA_FWD_PAIRS) // 2:
        if EXTRA_FWD_PAIRS[i * 2] == key and EXTRA_FWD_PAIRS[i * 2 + 1] == value:
            return True
        i += 1
    return False


def _preimage_lower_bound(target: Int) -> Int:
    var count = len(PREIMAGE_PAIRS) // 2
    var lo = 0
    var hi = count
    while lo < hi:
        var mid = lo + (hi - lo) // 2
        if PREIMAGE_PAIRS[mid * 2] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _extra_inverse_lower_bound(value: Int) -> Int:
    var count = len(EXTRA_INV_PAIRS) // 2
    var lo = 0
    var hi = count
    while lo < hi:
        var mid = lo + (hi - lo) // 2
        if EXTRA_INV_PAIRS[mid * 2] < value:
            lo = mid + 1
        else:
            hi = mid
    return lo


def literal_matches(
    input_cp: Int, pattern_cp: Int, ignorecase: Bool, ascii_mode: Bool
) -> Bool:
    """Match one literal codepoint with the active case-insensitive mode."""
    if not ignorecase:
        return input_cp == pattern_cp
    if ascii_mode:
        return ascii_lower(input_cp) == ascii_lower(pattern_cp)
    var lo = simple_lower(pattern_cp)
    var li = simple_lower(input_cp)
    if li == lo:
        return True
    return _extra_forward_contains(lo, li)


def case_candidate_in_ranges(ranges: List[Int], target: Int) -> Bool:
    """Check whether target or a simple-lower preimage of target is in ranges."""
    if _list_ranges_contains(ranges, target):
        return True
    var count = len(PREIMAGE_PAIRS) // 2
    var idx = _preimage_lower_bound(target)
    while idx < count and PREIMAGE_PAIRS[idx * 2] == target:
        if _list_ranges_contains(ranges, PREIMAGE_PAIRS[idx * 2 + 1]):
            return True
        idx += 1
    return False


def class_ranges_match(
    input_cp: Int,
    ranges: List[Int],
    ignorecase: Bool,
    ascii_mode: Bool,
) -> Bool:
    """Match non-category class ranges/literals, including ignore-case modes."""
    if not ignorecase:
        return _list_ranges_contains(ranges, input_cp)
    if ascii_mode:
        var lc = ascii_lower(input_cp)
        if _list_ranges_contains(ranges, lc):
            return True
        var uc = ascii_upper(lc)
        return uc != lc and _list_ranges_contains(ranges, uc)
    var lc = simple_lower(input_cp)
    if case_candidate_in_ranges(ranges, lc):
        return True
    # Input lower maps into an extra case of a class member lower key.
    var count = len(EXTRA_INV_PAIRS) // 2
    var idx = _extra_inverse_lower_bound(lc)
    while idx < count and EXTRA_INV_PAIRS[idx * 2] == lc:
        var key = EXTRA_INV_PAIRS[idx * 2 + 1]
        if case_candidate_in_ranges(ranges, key):
            return True
        idx += 1
    return False


def is_identifier_start(cp: Int) -> Bool:
    return _range_table_contains(XID_START_RANGES, cp)


def is_identifier_continue(cp: Int) -> Bool:
    return _range_table_contains(XID_CONTINUE_RANGES, cp)


def is_valid_identifier(cps: List[Int]) -> Bool:
    if len(cps) == 0:
        return False
    if not is_identifier_start(cps[0]):
        return False
    for i in range(1, len(cps)):
        if not is_identifier_continue(cps[i]):
            return False
    return True


def codepoint_to_string(cp: Int) raises -> String:
    var out = String("")
    append_codepoint(out, cp)
    return out^


def copy_string(text: String) -> String:
    var out = String("")
    for cp in text.codepoints():
        out.append(cp)
    return out^


def append_codepoint(mut out: String, cp: Int) raises:
    """Append a validated Unicode scalar, encoding non-Latin-1 via UTF-8."""
    if not is_valid_scalar(cp):
        parse_error("invalid Unicode code point")
    if cp <= 0xFF:
        out.append(Codepoint(UInt8(cp)))
        return
    var bytes = List[UInt8]()
    if cp < 0x800:
        bytes.append(UInt8(0xC0 | (cp >> 6)))
        bytes.append(UInt8(0x80 | (cp & 0x3F)))
    elif cp < 0x10000:
        bytes.append(UInt8(0xE0 | (cp >> 12)))
        bytes.append(UInt8(0x80 | ((cp >> 6) & 0x3F)))
        bytes.append(UInt8(0x80 | (cp & 0x3F)))
    else:
        bytes.append(UInt8(0xF0 | (cp >> 18)))
        bytes.append(UInt8(0x80 | ((cp >> 12) & 0x3F)))
        bytes.append(UInt8(0x80 | ((cp >> 6) & 0x3F)))
        bytes.append(UInt8(0x80 | (cp & 0x3F)))
    out += String(from_utf8=Span(bytes))
