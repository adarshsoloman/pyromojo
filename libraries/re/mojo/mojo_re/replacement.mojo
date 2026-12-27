"""Replacement-template parsing and expansion for mojo_re."""

from std.collections import List

from mojo_re.common import (
    MAX_GROUPS,
    checked_output_add,
    replacement_error,
)
from mojo_re.unicode import (
    append_codepoint,
    codepoint_to_string,
    is_valid_identifier,
)


struct TemplatePart(Movable):
    var is_group: Bool
    var group: Int
    var text: String

    def __init__(out self):
        self.is_group = False
        self.group = -1
        self.text = String("")


struct Template(Movable):
    var parts: List[TemplatePart]

    def __init__(out self):
        self.parts = List[TemplatePart]()


def _is_ascii_digit(cp: Int) -> Bool:
    return cp >= 48 and cp <= 57


def _is_ascii_alpha(cp: Int) -> Bool:
    return (cp >= 65 and cp <= 90) or (cp >= 97 and cp <= 122)


def _is_oct(cp: Int) -> Bool:
    return cp >= 48 and cp <= 55


def _cp_to_string(cp: Int) raises -> String:
    var out = String("")
    append_codepoint(out, cp)
    return out^


def _append_literal_part(mut parts: List[TemplatePart], mut literal: String):
    if literal.byte_length() == 0:
        return
    var part = TemplatePart()
    part.is_group = False
    part.text = literal^
    parts.append(part^)
    literal = String("")


def _append_group_part(mut parts: List[TemplatePart], group: Int):
    var part = TemplatePart()
    part.is_group = True
    part.group = group
    parts.append(part^)


def _parse_repl_uint(digits: List[Int], pos_hint: Int) raises -> Int:
    var value = 0
    for cp in digits:
        var d = cp - 48
        if value > (MAX_GROUPS - d) // 10:
            replacement_error("invalid group reference at position " + String(pos_hint))
        value = value * 10 + d
    return value


def _resolve_group_name(
    name_cps: List[Int], names: List[String], pos_hint: Int
) raises -> Int:
    var all_digits = True
    for cp in name_cps:
        if not _is_ascii_digit(cp):
            all_digits = False
    if all_digits:
        return _parse_repl_uint(name_cps, pos_hint)
    if not is_valid_identifier(name_cps):
        replacement_error("bad character in group name")
    var name = String("")
    for cp in name_cps:
        append_codepoint(name, cp)
    for g in range(1, len(names)):
        if names[g] == name:
            return g
    replacement_error("unknown group name " + name)
    return -1


def parse_template(template: String, names: List[String]) raises -> Template:
    """Parse a replacement template using pattern group names (index 0 = "")."""
    var cps = List[Int]()
    for cp in template.codepoints():
        cps.append(Int(cp))
    var groups = len(names) - 1
    var parts = List[TemplatePart]()
    var literal = String("")
    var i = 0
    while i < len(cps):
        var cp = cps[i]
        i += 1
        if cp != 92:  # backslash
            append_codepoint(literal, cp)
            continue
        if i >= len(cps):
            replacement_error("bad escape (end of pattern)")
        var c = cps[i]
        i += 1
        if c == 103:  # g
            if i >= len(cps) or cps[i] != 60:  # <
                replacement_error("missing <")
            i += 1
            var name_cps = List[Int]()
            var closed = False
            while i < len(cps):
                if cps[i] == 62:  # >
                    closed = True
                    i += 1
                    break
                name_cps.append(cps[i])
                i += 1
            if not closed:
                replacement_error("missing >, unterminated name")
            if len(name_cps) == 0:
                replacement_error("missing group name")
            var gid = _resolve_group_name(name_cps, names, i)
            if gid > groups:
                replacement_error("invalid group reference " + String(gid))
            _append_literal_part(parts, literal)
            _append_group_part(parts, gid)
            continue
        if c == 48:  # 0
            var digits = List[Int]()
            digits.append(48)
            for _ in range(2):
                if i < len(cps) and _is_oct(cps[i]):
                    digits.append(cps[i])
                    i += 1
                else:
                    break
            var value = 0
            for dcp in digits:
                value = value * 8 + (dcp - 48)
            value = value & 0xFF
            append_codepoint(literal, value)
            continue
        if c >= 49 and c <= 57:
            var digits = List[Int]()
            digits.append(c)
            if i < len(cps) and _is_ascii_digit(cps[i]):
                digits.append(cps[i])
                i += 1
                if (
                    _is_oct(c)
                    and _is_oct(digits[1])
                    and i < len(cps)
                    and _is_oct(cps[i])
                ):
                    digits.append(cps[i])
                    i += 1
                    var value = 0
                    for dcp in digits:
                        value = value * 8 + (dcp - 48)
                    if value > 0o377:
                        replacement_error(
                            "octal escape value outside of range 0-0o377"
                        )
                    append_codepoint(literal, value)
                    continue
            var gid = 0
            for dcp in digits:
                gid = gid * 10 + (dcp - 48)
            if gid > groups:
                replacement_error("invalid group reference " + String(gid))
            _append_literal_part(parts, literal)
            _append_group_part(parts, gid)
            continue
        # Standard escapes and literal escaped non-letters.
        if c == 97:
            append_codepoint(literal, 7)
        elif c == 98:
            append_codepoint(literal, 8)
        elif c == 102:
            append_codepoint(literal, 12)
        elif c == 110:
            append_codepoint(literal, 10)
        elif c == 114:
            append_codepoint(literal, 13)
        elif c == 116:
            append_codepoint(literal, 9)
        elif c == 118:
            append_codepoint(literal, 11)
        elif c == 92:
            append_codepoint(literal, 92)
        elif _is_ascii_alpha(c):
            replacement_error("bad escape \\" + codepoint_to_string(c))
        else:
            # CPython preserves the backslash for unknown non-letter escapes.
            append_codepoint(literal, 92)
            append_codepoint(literal, c)
    _append_literal_part(parts, literal)
    var result = Template()
    result.parts = parts^
    return result^


def append_output(mut out: String, mut out_bytes: Int, piece: String) raises:
    var added = piece.byte_length()
    out_bytes = checked_output_add(out_bytes, added)
    for cp in piece.codepoints():
        out.append(cp)


def expand_into(
    mut out: String,
    mut out_bytes: Int,
    template: Template,
    texts: List[Optional[String]],
) raises:
    for i in range(len(template.parts)):
        if not template.parts[i].is_group:
            append_output(out, out_bytes, template.parts[i].text)
            continue
        var gid = template.parts[i].group
        if gid < 0 or gid >= len(texts):
            replacement_error("invalid group reference " + String(gid))
        if texts[gid].__bool__():
            append_output(out, out_bytes, texts[gid].value())
