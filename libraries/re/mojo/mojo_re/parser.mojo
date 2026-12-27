"""Recursive-descent parser for the approved mojo_re v0.1.0 syntax."""

from std.collections import List, Dict

from mojo_re.ast import (
    AK_BEGINNING,
    AK_BEGINNING_STRING,
    AK_BOUNDARY,
    AK_END,
    AK_END_STRING,
    AK_NON_BOUNDARY,
    ClassDesc,
    NK_ANY,
    NK_ASSERT,
    NK_AT,
    NK_BRANCH,
    NK_CLASS,
    NK_CONCAT,
    NK_EMPTY,
    NK_GROUP,
    NK_GROUPREF,
    NK_LITERAL,
    NK_REPEAT,
    Node,
    ParsedPattern,
    WIDTH_INFINITY,
    capped_add,
    capped_mul,
)
from mojo_re.common import (
    ASCII,
    CAT_DIGIT,
    CAT_NOT_DIGIT,
    CAT_NOT_SPACE,
    CAT_NOT_WORD,
    CAT_SPACE,
    CAT_WORD,
    DOTALL,
    IGNORECASE,
    MAX_GROUPS,
    MAX_NESTING_DEPTH,
    MAX_PATTERN_CODEPOINTS,
    MAX_REPEAT,
    MAX_REPEAT_VALID,
    MULTILINE,
    UNICODE,
    VERBOSE,
    finalize_flags,
    is_valid_scalar,
    limit_error,
    parse_error,
    value_error,
    validate_raw_flags,
)
from mojo_re.tokens import (
    TOK_CHAR,
    TOK_END,
    TOK_ESCAPE,
    Tokenizer,
)
from mojo_re.unicode import (
    append_codepoint,
    codepoint_to_string,
    is_valid_identifier,
)


struct ClassAtom(Movable):
    var is_category: Bool
    var value: Int

    def __init__(out self, is_category: Bool, value: Int):
        self.is_category = is_category
        self.value = value


struct DigitParse(Movable):
    var present: Bool
    var value: Int
    var overflow: Bool

    def __init__(out self, present: Bool, value: Int, overflow: Bool):
        self.present = present
        self.value = value
        self.overflow = overflow


struct GroupOutcome(Movable):
    var node_id: Int
    var flags_changed: Bool
    var new_flags: Int

    def __init__(out self, node_id: Int, flags_changed: Bool, new_flags: Int):
        self.node_id = node_id
        self.flags_changed = flags_changed
        self.new_flags = new_flags


struct InlineFlagsOutcome(Movable):
    var is_global: Bool
    var add_flags: Int
    var del_flags: Int
    var child_flags: Int

    def __init__(
        out self, is_global: Bool, add_flags: Int, del_flags: Int, child_flags: Int
    ):
        self.is_global = is_global
        self.add_flags = add_flags
        self.del_flags = del_flags
        self.child_flags = child_flags


def _is_ascii_alpha(cp: Int) -> Bool:
    return (cp >= 65 and cp <= 90) or (cp >= 97 and cp <= 122)


def _is_ascii_digit(cp: Int) -> Bool:
    return cp >= 48 and cp <= 57


def _is_oct_digit(cp: Int) -> Bool:
    return cp >= 48 and cp <= 55


def _hex_value(cps: List[Int]) -> Int:
    var value = 0
    for cp in cps:
        if cp >= 48 and cp <= 57:
            value = value * 16 + (cp - 48)
        elif cp >= 65 and cp <= 70:
            value = value * 16 + (cp - 65 + 10)
        else:
            value = value * 16 + (cp - 97 + 10)
    return value


def _cps_to_string(cps: List[Int]) raises -> String:
    var out = String("")
    for cp in cps:
        append_codepoint(out, cp)
    return out^


def _is_verbose_space(cp: Int) -> Bool:
    return cp == 32 or cp == 9 or cp == 10 or cp == 13 or cp == 11 or cp == 12


def _flag_bit(cp: Int) raises -> Int:
    if cp == 97:  # a
        return ASCII
    if cp == 105:  # i
        return IGNORECASE
    if cp == 109:  # m
        return MULTILINE
    if cp == 115:  # s
        return DOTALL
    if cp == 120:  # x
        return VERBOSE
    if cp == 117:  # u
        return UNICODE
    if cp == 76:  # L
        value_error("LOCALE inline flag is not supported with String patterns")
    if cp == 116:  # t
        value_error("unsupported TEMPLATE inline flag")
    parse_error("unknown flag")
    return 0


def _is_flag_char(cp: Int) -> Bool:
    return (
        cp == 97
        or cp == 105
        or cp == 109
        or cp == 115
        or cp == 120
        or cp == 117
        or cp == 76
        or cp == 116
    )


struct Parser(Movable):
    var tok: Tokenizer
    var nodes: List[Node]
    var classes: List[ClassDesc]
    var groupindex: Dict[String, Int]
    var names: List[String]
    var group_width_min: List[Int]
    var group_width_max: List[Int]
    var group_closed: List[Bool]
    var group_count: Int
    var flags: Int
    var lookbehind_limit: Int

    def __init__(out self, cps: List[Int], flags: Int) raises:
        self.tok = Tokenizer(cps.copy())
        self.nodes = List[Node]()
        self.classes = List[ClassDesc]()
        self.groupindex = Dict[String, Int]()
        self.names = List[String]()
        self.names.append("")
        self.group_width_min = List[Int]()
        self.group_width_max = List[Int]()
        self.group_closed = List[Bool]()
        self.group_width_min.append(0)
        self.group_width_max.append(0)
        self.group_closed.append(True)
        self.group_count = 0
        self.flags = flags
        self.lookbehind_limit = -1

    def _add(mut self, var node: Node) -> Int:
        self.nodes.append(node^)
        return len(self.nodes) - 1

    def _empty(mut self, flags: Int) -> Int:
        return self._add(Node(NK_EMPTY, flags=flags))

    def _literal_node(mut self, cp: Int, flags: Int) -> Int:
        return self._add(
            Node(NK_LITERAL, value=cp, flags=flags, min_width=1, max_width=1)
        )

    def _any_node(mut self, flags: Int) -> Int:
        return self._add(Node(NK_ANY, flags=flags, min_width=1, max_width=1))

    def _at_node(mut self, kind: Int, flags: Int) -> Int:
        return self._add(Node(NK_AT, value=kind, flags=flags))

    def _category_node(mut self, category: Int, flags: Int) -> Int:
        var desc = ClassDesc()
        desc.categories = category
        self.classes.append(desc^)
        return self._add(
            Node(
                NK_CLASS,
                value=len(self.classes) - 1,
                flags=flags,
                min_width=1,
                max_width=1,
            )
        )

    def _concat_node(mut self, children: List[Int], flags: Int) -> Int:
        if len(children) == 0:
            return self._empty(flags)
        if len(children) == 1:
            return children[0]
        var lo = 0
        var hi = 0
        for i in range(len(children)):
            var child_id = children[i]
            lo = capped_add(lo, self.nodes[child_id].min_width)
            hi = capped_add(hi, self.nodes[child_id].max_width)
            if i > 0:
                self.nodes[children[i - 1]].next_sibling = child_id
        return self._add(
            Node(
                NK_CONCAT,
                flags=flags,
                first_child=children[0],
                min_width=lo,
                max_width=hi,
            )
        )

    def _branch_node(mut self, children: List[Int], flags: Int) -> Int:
        if len(children) == 0:
            return self._empty(flags)
        if len(children) == 1:
            return children[0]
        var lo = WIDTH_INFINITY
        var hi = 0
        for i in range(len(children)):
            var child_id = children[i]
            var clo = self.nodes[child_id].min_width
            var chi = self.nodes[child_id].max_width
            if clo < lo:
                lo = clo
            if chi > hi:
                hi = chi
            if i > 0:
                self.nodes[children[i - 1]].next_sibling = child_id
        return self._add(
            Node(
                NK_BRANCH,
                flags=flags,
                first_child=children[0],
                min_width=lo,
                max_width=hi,
            )
        )

    def _group_node(mut self, gid: Int, body: Int, flags: Int) -> Int:
        var lo = 0
        var hi = 0
        if body >= 0:
            lo = self.nodes[body].min_width
            hi = self.nodes[body].max_width
        return self._add(
            Node(
                NK_GROUP,
                value=gid,
                flags=flags,
                first_child=body,
                min_width=lo,
                max_width=hi,
            )
        )

    def _repeat_node(
        mut self, body: Int, min_rep: Int, max_rep: Int, lazy: Bool, flags: Int
    ) -> Int:
        var body_lo = 0
        var body_hi = 0
        if body >= 0:
            body_lo = self.nodes[body].min_width
            body_hi = self.nodes[body].max_width
        var lo = capped_mul(body_lo, min_rep)
        var hi = 0
        if body_hi != 0:
            if max_rep >= MAX_REPEAT:
                hi = WIDTH_INFINITY
            else:
                hi = capped_mul(body_hi, max_rep)
        return self._add(
            Node(
                NK_REPEAT,
                flags=flags,
                first_child=body,
                repeat_min=min_rep,
                repeat_max=max_rep,
                lazy=lazy,
                min_width=lo,
                max_width=hi,
            )
        )

    def _assert_node(
        mut self, direction: Int, positive: Bool, body: Int, flags: Int
    ) -> Int:
        return self._add(
            Node(
                NK_ASSERT,
                flags=flags,
                aux=direction,
                positive=positive,
                first_child=body,
            )
        )

    def _groupref_node(mut self, gid: Int, flags: Int, token_pos: Int) raises -> Int:
        self._check_group_ref(gid, token_pos)
        return self._add(
            Node(
                NK_GROUPREF,
                value=gid,
                flags=flags,
                min_width=self.group_width_min[gid],
                max_width=self.group_width_max[gid],
            )
        )

    def _open_group(mut self, name: String, named: Bool) raises -> Int:
        self.group_count += 1
        if self.group_count > MAX_GROUPS:
            limit_error("too many groups (limit 65535)")
        self.names.append(name.copy())
        self.group_width_min.append(0)
        self.group_width_max.append(0)
        self.group_closed.append(False)
        if named:
            if name in self.groupindex:
                parse_error("redefinition of group name " + name)
            self.groupindex[name] = self.group_count
        return self.group_count

    def _close_group(mut self, gid: Int, body: Int):
        var lo = 0
        var hi = 0
        if body >= 0:
            lo = self.nodes[body].min_width
            hi = self.nodes[body].max_width
        self.group_width_min[gid] = lo
        self.group_width_max[gid] = hi
        self.group_closed[gid] = True

    def _check_group_ref(mut self, gid: Int, token_pos: Int) raises:
        if gid < 1 or gid > self.group_count:
            parse_error(
                "invalid group reference "
                + String(gid)
                + " at position "
                + String(token_pos)
            )
        if not self.group_closed[gid]:
            parse_error("cannot refer to an open group")
        if self.lookbehind_limit >= 0 and gid >= self.lookbehind_limit:
            parse_error("cannot refer to group defined in the same lookbehind subpattern")

    def _read_decimal(mut self) raises -> DigitParse:
        var present = False
        var value = 0
        var overflow = False
        while self.tok.cur_kind == TOK_CHAR and _is_ascii_digit(self.tok.cur_cp):
            var d = self.tok.cur_cp - 48
            _ = self.tok.get()
            present = True
            if not overflow:
                if value > (MAX_REPEAT_VALID - d) // 10:
                    overflow = True
                else:
                    value = value * 10 + d
        return DigitParse(present, value, overflow)

    def _read_hex_escape(mut self, count: Int, name: String) raises -> Int:
        var digits = self.tok.getwhile_hex(count)
        if len(digits) != count:
            parse_error("incomplete escape " + name)
        return _hex_value(digits)

    def _class_escape(mut self, esc_cp: Int, pos: Int) raises -> ClassAtom:
        if esc_cp == 97:  # a
            return ClassAtom(False, 7)
        if esc_cp == 98:  # b
            return ClassAtom(False, 8)
        if esc_cp == 102:  # f
            return ClassAtom(False, 12)
        if esc_cp == 110:  # n
            return ClassAtom(False, 10)
        if esc_cp == 114:  # r
            return ClassAtom(False, 13)
        if esc_cp == 116:  # t
            return ClassAtom(False, 9)
        if esc_cp == 118:  # v
            return ClassAtom(False, 11)
        if esc_cp == 92:  # backslash
            return ClassAtom(False, 92)
        if esc_cp == 100:  # d
            return ClassAtom(True, CAT_DIGIT)
        if esc_cp == 68:  # D
            return ClassAtom(True, CAT_NOT_DIGIT)
        if esc_cp == 115:  # s
            return ClassAtom(True, CAT_SPACE)
        if esc_cp == 83:  # S
            return ClassAtom(True, CAT_NOT_SPACE)
        if esc_cp == 119:  # w
            return ClassAtom(True, CAT_WORD)
        if esc_cp == 87:  # W
            return ClassAtom(True, CAT_NOT_WORD)
        if esc_cp == 120:  # x
            return ClassAtom(False, self._read_hex_escape(2, "\\x"))
        if esc_cp == 117:  # u
            var cp = self._read_hex_escape(4, "\\u")
            if not is_valid_scalar(cp):
                parse_error("invalid Unicode code point")
            return ClassAtom(False, cp)
        if esc_cp == 85:  # U
            var cp = self._read_hex_escape(8, "\\U")
            if not is_valid_scalar(cp):
                parse_error("invalid Unicode code point")
            return ClassAtom(False, cp)
        if esc_cp == 78:  # N
            value_error("unsupported \\N escape")
        if esc_cp >= 48 and esc_cp <= 55:
            var digits = List[Int]()
            digits.append(esc_cp)
            for cp in self.tok.getwhile_oct(2):
                digits.append(cp)
            var value = 0
            for cp in digits:
                value = value * 8 + (cp - 48)
            if value > 0o377:
                parse_error("octal escape value outside of range 0-0o377")
            return ClassAtom(False, value)
        if esc_cp >= 48 and esc_cp <= 57:
            parse_error("bad escape")
        if _is_ascii_alpha(esc_cp):
            parse_error("bad escape \\" + codepoint_to_string(esc_cp))
        return ClassAtom(False, esc_cp)

    def _parse_escape_node(mut self, esc_cp: Int, flags: Int, pos: Int) raises -> Int:
        if esc_cp == 97:
            return self._literal_node(7, flags)
        if esc_cp == 98:  # b boundary
            return self._at_node(AK_BOUNDARY, flags)
        if esc_cp == 66:  # B
            return self._at_node(AK_NON_BOUNDARY, flags)
        if esc_cp == 102:
            return self._literal_node(12, flags)
        if esc_cp == 110:
            return self._literal_node(10, flags)
        if esc_cp == 114:
            return self._literal_node(13, flags)
        if esc_cp == 116:
            return self._literal_node(9, flags)
        if esc_cp == 118:
            return self._literal_node(11, flags)
        if esc_cp == 92:
            return self._literal_node(92, flags)
        if esc_cp == 65:  # A
            return self._at_node(AK_BEGINNING_STRING, flags)
        if esc_cp == 90:  # Z
            return self._at_node(AK_END_STRING, flags)
        if esc_cp == 100:
            return self._category_node(CAT_DIGIT, flags)
        if esc_cp == 68:
            return self._category_node(CAT_NOT_DIGIT, flags)
        if esc_cp == 115:
            return self._category_node(CAT_SPACE, flags)
        if esc_cp == 83:
            return self._category_node(CAT_NOT_SPACE, flags)
        if esc_cp == 119:
            return self._category_node(CAT_WORD, flags)
        if esc_cp == 87:
            return self._category_node(CAT_NOT_WORD, flags)
        if esc_cp == 120:
            return self._literal_node(self._read_hex_escape(2, "\\x"), flags)
        if esc_cp == 117:
            var cp = self._read_hex_escape(4, "\\u")
            if not is_valid_scalar(cp):
                parse_error("invalid Unicode code point")
            return self._literal_node(cp, flags)
        if esc_cp == 85:
            var cp = self._read_hex_escape(8, "\\U")
            if not is_valid_scalar(cp):
                parse_error("invalid Unicode code point")
            return self._literal_node(cp, flags)
        if esc_cp == 78:
            value_error("unsupported \\N escape")
        if esc_cp == 48:  # 0
            var digits = List[Int]()
            digits.append(48)
            for cp in self.tok.getwhile_oct(2):
                digits.append(cp)
            var value = 0
            for cp in digits:
                value = value * 8 + (cp - 48)
            return self._literal_node(value, flags)
        if esc_cp >= 49 and esc_cp <= 57:
            var digits = List[Int]()
            digits.append(esc_cp)
            if self.tok.cur_kind == TOK_CHAR and _is_ascii_digit(self.tok.cur_cp):
                var second = self.tok.cur_cp
                _ = self.tok.get()
                digits.append(second)
                if (
                    _is_oct_digit(esc_cp)
                    and _is_oct_digit(second)
                    and self.tok.cur_kind == TOK_CHAR
                    and _is_oct_digit(self.tok.cur_cp)
                ):
                    digits.append(self.tok.cur_cp)
                    _ = self.tok.get()
                    var value = 0
                    for cp in digits:
                        value = value * 8 + (cp - 48)
                    if value > 0o377:
                        parse_error("octal escape value outside of range 0-0o377")
                    return self._literal_node(value, flags)
            var gid = 0
            for cp in digits:
                gid = gid * 10 + (cp - 48)
            return self._groupref_node(gid, flags, pos)
        if _is_ascii_alpha(esc_cp):
            parse_error("bad escape \\" + codepoint_to_string(esc_cp))
        return self._literal_node(esc_cp, flags)

    def _class_atom(
        mut self, allow_close_bracket: Bool, start_pos: Int
    ) raises -> ClassAtom:
        if self.tok.cur_kind == TOK_ESCAPE:
            var t = self.tok.get()
            return self._class_escape(t.cp, t.pos)
        var t = self.tok.get()
        if t.kind == TOK_END:
            parse_error(
                "unterminated character set at position " + String(start_pos)
            )
        if t.kind == TOK_CHAR and t.cp == 93 and allow_close_bracket:
            return ClassAtom(False, 93)
        return ClassAtom(False, t.cp)

    def _parse_class(mut self, flags: Int, start_pos: Int) raises -> Int:
        var negated = self.tok.match_char(94)  # ^
        var desc = ClassDesc()
        desc.negated = negated
        var has_any = False
        while True:
            if self.tok.is_end():
                parse_error(
                    "unterminated character set at position " + String(start_pos)
                )
            if self.tok.is_char(93) and has_any:  # ]
                _ = self.tok.get()
                break
            var atom1 = self._class_atom(not has_any, start_pos)
            has_any = True
            if self.tok.match_char(45):  # -
                if self.tok.is_end():
                    parse_error(
                        "unterminated character set at position " + String(start_pos)
                    )
                if self.tok.is_char(93):
                    _ = self.tok.get()
                    if atom1.is_category:
                        desc.categories |= atom1.value
                    else:
                        desc.ranges.append(atom1.value)
                        desc.ranges.append(atom1.value)
                    desc.ranges.append(45)
                    desc.ranges.append(45)
                    break
                var range_end_pos = self.tok.pos()
                var atom2 = self._class_atom(False, start_pos)
                if atom1.is_category or atom2.is_category:
                    parse_error(
                        "bad character range at position " + String(range_end_pos)
                    )
                if atom2.value < atom1.value:
                    parse_error(
                        "bad character range at position " + String(range_end_pos)
                    )
                desc.ranges.append(atom1.value)
                desc.ranges.append(atom2.value)
            else:
                if atom1.is_category:
                    desc.categories |= atom1.value
                else:
                    desc.ranges.append(atom1.value)
                    desc.ranges.append(atom1.value)
        self.classes.append(desc^)
        return self._add(
            Node(
                NK_CLASS,
                value=len(self.classes) - 1,
                flags=flags,
                min_width=1,
                max_width=1,
            )
        )

    def _parse_inline_flags(
        mut self, current_flags: Int, allow_global: Bool
    ) raises -> InlineFlagsOutcome:
        var add_flags = 0
        var del_flags = 0
        if not self.tok.is_char(45):  # '-'
            while True:
                if self.tok.is_end():
                    parse_error("missing -, : or )")
                if self.tok.cur_kind != TOK_CHAR:
                    parse_error("unknown flag")
                var cp = self.tok.cur_cp
                if cp == 45 or cp == 41 or cp == 58:
                    break
                if not _is_flag_char(cp):
                    if _is_ascii_alpha(cp):
                        parse_error("unknown flag")
                    parse_error("missing -, : or )")
                var bit = _flag_bit(cp)
                if (bit & (ASCII | UNICODE)) != 0:
                    var existing_type = add_flags & (ASCII | UNICODE)
                    if existing_type != 0 and existing_type != bit:
                        value_error("inline flags 'a' and 'u' are incompatible")
                add_flags |= bit
                _ = self.tok.get()
        if self.tok.is_char(41):  # ')'
            _ = self.tok.get()
            if not allow_global:
                parse_error("global flags not at the start of the expression")
            self.flags |= add_flags
            return InlineFlagsOutcome(True, add_flags, 0, self.flags)
        if self.tok.is_char(58):  # ':'
            _ = self.tok.get()
            var child = current_flags
            if (add_flags & (ASCII | UNICODE)) != 0:
                child = child & ~(ASCII | UNICODE)
            child = (child | add_flags) & ~del_flags
            return InlineFlagsOutcome(False, add_flags, del_flags, child)
        if self.tok.is_char(45):  # '-'
            _ = self.tok.get()
            if self.tok.is_end():
                parse_error("missing flag")
            if self.tok.cur_kind != TOK_CHAR or not _is_flag_char(self.tok.cur_cp):
                if self.tok.cur_kind == TOK_CHAR and _is_ascii_alpha(self.tok.cur_cp):
                    parse_error("unknown flag")
                parse_error("missing flag")
            while True:
                if self.tok.is_end():
                    parse_error("missing :")
                if self.tok.cur_kind != TOK_CHAR:
                    parse_error("unknown flag")
                var cp = self.tok.cur_cp
                if cp == 58:
                    _ = self.tok.get()
                    break
                if cp == 41:
                    parse_error("missing :")
                if not _is_flag_char(cp):
                    if _is_ascii_alpha(cp):
                        parse_error("unknown flag")
                    parse_error("missing :")
                var bit = _flag_bit(cp)
                if (bit & (ASCII | UNICODE)) != 0:
                    value_error("inline flags 'a' and 'u' cannot be turned off")
                del_flags |= bit
                _ = self.tok.get()
            if (add_flags & del_flags) != 0:
                parse_error("bad inline flags: flag turned on and off")
            var child = current_flags
            if (add_flags & (ASCII | UNICODE)) != 0:
                child = child & ~(ASCII | UNICODE)
            child = (child | add_flags) & ~del_flags
            return InlineFlagsOutcome(False, add_flags, del_flags, child)
        if self.tok.is_end():
            parse_error("missing -, : or )")
        if self.tok.cur_kind == TOK_CHAR and _is_ascii_alpha(self.tok.cur_cp):
            parse_error("unknown flag")
        parse_error("missing -, : or )")
        return InlineFlagsOutcome(False, 0, 0, current_flags)

    def _parse_group(
        mut self,
        child_depth: Int,
        flags: Int,
        verbose: Bool,
        allow_global: Bool,
        start_pos: Int,
    ) raises -> GroupOutcome:
        if not self.tok.match_char(63):  # '?'
            var gid = self._open_group("", False)
            var body = self.parse_sub(child_depth, flags, verbose)
            if not self.tok.match_char(41):  # ')'
                parse_error(
                    "missing ), unterminated subpattern at position " + String(start_pos)
                )
            self._close_group(gid, body)
            return GroupOutcome(self._group_node(gid, body, flags), False, 0)

        if self.tok.is_end():
            parse_error("unexpected end of pattern")

        if self.tok.cur_kind == TOK_CHAR and (
            _is_flag_char(self.tok.cur_cp) or self.tok.cur_cp == 45
        ):
            var inline = self._parse_inline_flags(flags, allow_global)
            if inline.is_global:
                return GroupOutcome(-1, True, inline.child_flags)
            var body = self.parse_sub(
                child_depth, inline.child_flags, (inline.child_flags & VERBOSE) != 0
            )
            if not self.tok.match_char(41):
                parse_error(
                    "missing ), unterminated subpattern at position " + String(start_pos)
                )
            return GroupOutcome(
                self._group_node(0, body, inline.child_flags), False, 0
            )

        var ext = self.tok.get()
        if ext.kind != TOK_CHAR:
            parse_error("unknown extension")
        var cp = ext.cp
        if cp == 80:  # P
            if self.tok.is_end():
                parse_error("unexpected end of pattern")
            if self.tok.is_char(60):  # <
                _ = self.tok.get()
                var name_cps = self.tok.getuntil(62, "group name")
                if not is_valid_identifier(name_cps):
                    parse_error("bad character in group name")
                var name = _cps_to_string(name_cps)
                var gid = self._open_group(name, True)
                var body = self.parse_sub(child_depth, flags, verbose)
                if not self.tok.match_char(41):
                    parse_error(
                        "missing ), unterminated subpattern at position "
                        + String(start_pos)
                    )
                self._close_group(gid, body)
                return GroupOutcome(self._group_node(gid, body, flags), False, 0)
            if self.tok.is_char(61):  # =
                _ = self.tok.get()
                var name_cps = self.tok.getuntil(41, "group name")
                if not is_valid_identifier(name_cps):
                    parse_error("bad character in group name")
                var name = _cps_to_string(name_cps)
                if name not in self.groupindex:
                    parse_error("unknown group name " + name)
                var gid = self.groupindex[name]
                self._check_group_ref(gid, ext.pos)
                return GroupOutcome(
                    self._groupref_node(gid, flags, ext.pos), False, 0
                )
            var bad = self.tok.get()
            if bad.kind == TOK_END:
                parse_error("unexpected end of pattern")
            parse_error("unknown extension ?P")
        if cp == 58:  # :
            var body = self.parse_sub(child_depth, flags, verbose)
            if not self.tok.match_char(41):
                parse_error(
                    "missing ), unterminated subpattern at position " + String(start_pos)
                )
            return GroupOutcome(self._group_node(0, body, flags), False, 0)
        if cp == 35:  # #
            while True:
                if self.tok.is_end():
                    parse_error(
                        "missing ), unterminated comment at position "
                        + String(start_pos)
                    )
                var t = self.tok.get()
                if t.kind == TOK_CHAR and t.cp == 41:
                    break
            return GroupOutcome(-1, False, 0)
        if cp == 61 or cp == 33 or cp == 60:  # = ! <
            var direction = 1
            var positive = cp == 61
            if cp == 60:
                if self.tok.is_end():
                    parse_error("unexpected end of pattern")
                var next_tok = self.tok.get()
                if next_tok.kind != TOK_CHAR or (
                    next_tok.cp != 61 and next_tok.cp != 33
                ):
                    parse_error("unknown extension ?<")
                direction = -1
                positive = next_tok.cp == 61
            var old_limit = self.lookbehind_limit
            if direction < 0 and self.lookbehind_limit < 0:
                self.lookbehind_limit = self.group_count + 1
            var body = self.parse_sub(child_depth, flags, verbose)
            if direction < 0 and old_limit < 0:
                self.lookbehind_limit = -1
            if not self.tok.match_char(41):
                parse_error(
                    "missing ), unterminated subpattern at position " + String(start_pos)
                )
            return GroupOutcome(
                self._assert_node(direction, positive, body, flags), False, 0
            )
        if cp == 40:  # (
            value_error("unsupported conditional group")
        if cp == 62:  # >
            value_error("unsupported atomic group")
        parse_error("unknown extension")
        return GroupOutcome(-1, False, 0)

    def _handle_repeat_token(
        mut self, mut items: List[Int], cp: Int, pos: Int, flags: Int
    ) raises:
        var min_rep = 0
        var max_rep = MAX_REPEAT
        if cp == 43:  # +
            min_rep = 1
        elif cp == 63:  # ?
            max_rep = 1
        elif cp == 42:  # *
            pass
        else:
            var saved = self.tok.pos()
            if self.tok.is_char(125):  # }
                items.append(self._literal_node(123, flags))
                return
            var lo = self._read_decimal()
            var hi = DigitParse(False, 0, False)
            var has_comma = self.tok.match_char(44)  # ,
            if has_comma:
                hi = self._read_decimal()
            if not self.tok.match_char(125):  # }
                self.tok.seek(saved)
                items.append(self._literal_node(123, flags))
                return
            if lo.present and lo.overflow:
                limit_error("repetition number too large")
            if has_comma and hi.present and hi.overflow:
                limit_error("repetition number too large")
            if lo.present:
                if lo.value >= MAX_REPEAT:
                    limit_error("repetition number too large")
                min_rep = lo.value
            else:
                min_rep = 0
            if has_comma:
                if hi.present:
                    if hi.value >= MAX_REPEAT:
                        limit_error("repetition number too large")
                    max_rep = hi.value
                else:
                    max_rep = MAX_REPEAT
            else:
                if lo.present:
                    max_rep = lo.value
            if max_rep < min_rep:
                parse_error("min repeat greater than max repeat")
        if len(items) == 0:
            parse_error("nothing to repeat at position " + String(pos))
        var last_id = items[len(items) - 1]
        var last_kind = self.nodes[last_id].kind
        if last_kind == NK_AT:
            parse_error("nothing to repeat at position " + String(pos))
        if last_kind == NK_REPEAT:
            parse_error("multiple repeat at position " + String(pos))
        var lazy = False
        if self.tok.match_char(63):  # ?
            lazy = True
        elif self.tok.match_char(43):  # +
            value_error("unsupported possessive quantifier")
        items[len(items) - 1] = self._repeat_node(
            last_id, min_rep, max_rep, lazy, flags
        )

    def parse_sequence(
        mut self, depth: Int, flags: Int, verbose: Bool, first: Bool
    ) raises -> Int:
        var items = List[Int]()
        var cur_flags = flags
        var cur_verbose = verbose
        while True:
            if self.tok.is_end():
                break
            if self.tok.cur_kind == TOK_CHAR and (
                self.tok.cur_cp == 124 or self.tok.cur_cp == 41
            ):
                break
            if self.tok.cur_kind == TOK_CHAR and cur_verbose:
                if _is_verbose_space(self.tok.cur_cp):
                    _ = self.tok.get()
                    continue
                if self.tok.cur_cp == 35:  # #
                    while True:
                        if self.tok.is_end():
                            break
                        var t = self.tok.get()
                        if t.kind == TOK_CHAR and t.cp == 10:
                            break
                    continue
            var tok = self.tok.get()
            if tok.kind == TOK_ESCAPE:
                var node = self._parse_escape_node(tok.cp, cur_flags, tok.pos)
                items.append(node)
                continue
            var cp = tok.cp
            if cp == 91:  # [
                items.append(self._parse_class(cur_flags, tok.pos))
            elif cp == 40:  # (
                var allow_global = depth == 0 and first and len(items) == 0
                var outcome = self._parse_group(
                    depth + 1, cur_flags, cur_verbose, allow_global, tok.pos
                )
                if outcome.node_id < 0:
                    if outcome.flags_changed:
                        cur_flags = outcome.new_flags
                        cur_verbose = (cur_flags & VERBOSE) != 0
                    continue
                items.append(outcome.node_id)
            elif cp == 46:  # .
                items.append(self._any_node(cur_flags))
            elif cp == 94:  # ^
                items.append(self._at_node(AK_BEGINNING, cur_flags))
            elif cp == 36:  # $
                items.append(self._at_node(AK_END, cur_flags))
            elif cp == 42 or cp == 43 or cp == 63 or cp == 123:
                self._handle_repeat_token(items, cp, tok.pos, cur_flags)
            else:
                items.append(self._literal_node(cp, cur_flags))
        return self._concat_node(items, cur_flags)

    def parse_sub(mut self, depth: Int, flags: Int, verbose: Bool) raises -> Int:
        if depth > MAX_NESTING_DEPTH:
            limit_error(
                "pattern nesting depth exceeds " + String(MAX_NESTING_DEPTH)
            )
        var alts = List[Int]()
        var cur_flags = flags
        var cur_verbose = verbose
        while True:
            var first = depth == 0 and len(alts) == 0
            var alt = self.parse_sequence(depth, cur_flags, cur_verbose, first)
            alts.append(alt)
            if self.tok.match_char(124):  # |
                if depth == 0:
                    cur_flags = self.flags
                    cur_verbose = (cur_flags & VERBOSE) != 0
                continue
            break
        return self._branch_node(alts, cur_flags)


def parse_pattern(pattern: String, flags: Int) raises -> ParsedPattern:
    """Parse a regex String into a flat AST and metadata."""
    var raw_flags = validate_raw_flags(flags)
    var cps = List[Int]()
    for cp in pattern.codepoints():
        if len(cps) >= MAX_PATTERN_CODEPOINTS:
            limit_error("pattern too long")
        cps.append(Int(cp))
    var parser = Parser(cps, raw_flags)
    var root = parser.parse_sub(0, raw_flags, (raw_flags & VERBOSE) != 0)
    if not parser.tok.is_end():
        if parser.tok.is_char(41):
            parse_error("unbalanced parenthesis")
        parse_error("unexpected trailing pattern token")
    var final_flags = finalize_flags(parser.flags)
    var parsed = ParsedPattern()
    parsed.nodes = parser.nodes.copy()
    parsed.root = root
    parsed.classes = parser.classes.copy()
    parsed.groups = parser.group_count
    parsed.names = parser.names.copy()
    parsed.groupindex = parser.groupindex.copy()
    parsed.flags = final_flags
    return parsed^
