"""Bounded backtracking bytecode VM and decoded input for mojo_re."""

from std.collections import List

from mojo_re.common import (
    CAT_DIGIT,
    CAT_LINEBREAK,
    CAT_NOT_DIGIT,
    CAT_NOT_LINEBREAK,
    CAT_NOT_SPACE,
    CAT_NOT_WORD,
    CAT_SPACE,
    CAT_WORD,
    MAX_MATCH_STEPS,
    MAX_OUTPUT_BYTES,
    unicode_byte_length,
    limit_error,
    match_error,
    size_error,
)
from mojo_re.compiler import (
    AT_BEGINNING,
    AT_BEGINNING_LINE,
    AT_BEGINNING_STRING,
    AT_BOUNDARY,
    AT_END,
    AT_END_LINE,
    AT_END_STRING,
    AT_NON_BOUNDARY,
    CharClass,
    OP_ANY,
    OP_ANY_ALL,
    OP_ASSERT,
    OP_AT,
    OP_BACKREF,
    OP_BACKREF_ICASE_ASCII,
    OP_BACKREF_ICASE_UNI,
    OP_CLASS,
    OP_FAIL,
    OP_JUMP,
    OP_LITERAL,
    OP_LITERAL_ICASE_ASCII,
    OP_LITERAL_ICASE_UNI,
    OP_MATCH,
    OP_REPEAT_BEGIN,
    OP_REPEAT_CHECK,
    OP_REPEAT_MARK,
    OP_SAVE_END,
    OP_SAVE_START,
    OP_SPLIT,
    Program,
)
from mojo_re.unicode import (
    ascii_lower,
    class_ranges_match,
    is_decimal,
    is_linebreak,
    is_space,
    is_word,
    literal_matches,
    simple_lower,
)


struct DecodedText(Movable):
    """Owned codepoint/byte-offset representation of a validated String."""

    var codepoints: List[Int]
    var byte_offsets: List[Int]
    var length: Int
    var byte_length: Int

    def __init__(out self, text: String) raises:
        var cps = List[Int]()
        var offs = List[Int]()
        offs.append(0)
        var offset = 0
        var working = 0
        for cp in text.codepoints():
            working = checked_working_add(working, 16)
            var value = Int(cp)
            cps.append(value)
            offset = checked_working_add(offset, unicode_byte_length(value))
            offs.append(offset)
        self.length = len(cps)
        self.byte_length = offset
        self.codepoints = cps^
        self.byte_offsets = offs^

    def slice_codepoints(self, text: String, start: Int, end: Int) raises -> String:
        if start < 0 or end < start or end > self.length:
            match_error("invalid match span")
        var a = self.byte_offsets[start]
        var b = self.byte_offsets[end]
        if a == b:
            return String("")
        return String(text[byte=a:b])


def checked_working_add(current: Int, added: Int) raises -> Int:
    if current < 0 or added < 0:
        size_error("negative decoded input working memory")
    if added > MAX_OUTPUT_BYTES or current > MAX_OUTPUT_BYTES - added:
        size_error("decoded input working memory exceeds 1073741824 bytes")
    return current + added


struct MatchBudget(Movable):
    var steps: Int
    var limit: Int

    def __init__(out self, limit: Int = MAX_MATCH_STEPS):
        self.steps = 0
        self.limit = limit

    def tick(mut self) raises:
        if self.steps >= self.limit:
            limit_error("match step budget exceeded")
        self.steps += 1


struct VMRunResult(Movable):
    """Successful VM outcome; capture slots stay in VMScratch."""

    var end_pos: Int

    def __init__(out self):
        self.end_pos = 0


struct VMScratch(Movable):
    """Reusable VM buffers owned by one Pattern operation."""

    var slots: List[Int]
    var frames_pc: List[Int]
    var frames_pos: List[Int]
    var frames_undo: List[Int]
    var undo_idx: List[Int]
    var undo_val: List[Int]
    var initial_slots: List[Int]

    def __init__(out self):
        self.slots = List[Int]()
        self.frames_pc = List[Int]()
        self.frames_pos = List[Int]()
        self.frames_undo = List[Int]()
        self.undo_idx = List[Int]()
        self.undo_val = List[Int]()
        self.initial_slots = List[Int]()


def _prepare_scratch(mut scratch: VMScratch, program: Program):
    if len(scratch.initial_slots) != program.num_slots:
        scratch.initial_slots.clear()
        for _ in range(program.num_slots):
            scratch.initial_slots.append(-1)


struct RawMatch(Movable):
    var start: Int
    var end: Int
    var capture_spans: List[Int]
    var lastindex: Int

    def __init__(out self):
        self.start = 0
        self.end = 0
        self.capture_spans = List[Int]()
        self.lastindex = -1


def _class_matches(cls: CharClass, cp: Int) -> Bool:
    var member = False
    var cats = cls.categories
    if cats != 0:
        var ascii_mode = cls.ascii_mode
        if (cats & CAT_DIGIT) != 0 and is_decimal(cp, ascii_mode):
            member = True
        if (cats & CAT_NOT_DIGIT) != 0 and not is_decimal(cp, ascii_mode):
            member = True
        if (cats & CAT_SPACE) != 0 and is_space(cp, ascii_mode):
            member = True
        if (cats & CAT_NOT_SPACE) != 0 and not is_space(cp, ascii_mode):
            member = True
        if (cats & CAT_WORD) != 0 and is_word(cp, ascii_mode):
            member = True
        if (cats & CAT_NOT_WORD) != 0 and not is_word(cp, ascii_mode):
            member = True
        if (cats & CAT_LINEBREAK) != 0 and is_linebreak(cp):
            member = True
        if (cats & CAT_NOT_LINEBREAK) != 0 and not is_linebreak(cp):
            member = True
    if not member and len(cls.ranges) > 0:
        member = class_ranges_match(
            cp, cls.ranges, cls.ignorecase, cls.ascii_mode
        )
    if cls.negated:
        return not member
    return member


def _anchor_matches(
    kind: Int, ascii_mode: Bool, decoded: DecodedText, pos: Int, endpos: Int
) -> Bool:
    if kind == AT_BEGINNING:
        return pos == 0
    if kind == AT_BEGINNING_STRING:
        return pos == 0
    if kind == AT_END_STRING:
        return pos == endpos
    if kind == AT_END:
        if pos == endpos:
            return True
        if pos < endpos and decoded.codepoints[pos] == 10 and pos + 1 == endpos:
            return True
        return False
    if kind == AT_BEGINNING_LINE:
        if pos == 0:
            return True
        return pos > 0 and pos <= endpos and decoded.codepoints[pos - 1] == 10
    if kind == AT_END_LINE:
        if pos == endpos:
            return True
        return pos < endpos and decoded.codepoints[pos] == 10
    if kind == AT_BOUNDARY or kind == AT_NON_BOUNDARY:
        if pos == 0 and endpos == 0:
            return False
        var prev_word = False
        if pos > 0:
            prev_word = is_word(decoded.codepoints[pos - 1], ascii_mode)
        var next_word = False
        if pos < endpos:
            next_word = is_word(decoded.codepoints[pos], ascii_mode)
        var boundary = prev_word != next_word
        if kind == AT_BOUNDARY:
            return boundary
        return not boundary
    return False


def _require_slot(slots: List[Int], idx: Int) raises:
    if idx < 0 or idx >= len(slots):
        match_error("invalid VM slot index")


def _set_slot(
    mut slots: List[Int],
    mut undo_idx: List[Int],
    mut undo_val: List[Int],
    idx: Int,
    value: Int,
) raises:
    _require_slot(slots, idx)
    if slots[idx] == value:
        return
    undo_idx.append(idx)
    undo_val.append(slots[idx])
    slots[idx] = value


def _restore_slots(
    mut slots: List[Int],
    mut undo_idx: List[Int],
    mut undo_val: List[Int],
    mark: Int,
):
    while len(undo_idx) > mark:
        var idx = undo_idx.pop()
        var value = undo_val.pop()
        slots[idx] = value


def _run_vm(
    program: Program,
    decoded: DecodedText,
    start_pc: Int,
    start_pos: Int,
    endpos: Int,
    require_full: Bool,
    require_end: Int,
    require_nonempty: Bool,
    initial_slots: List[Int],
    mut slots: List[Int],
    mut frames_pc: List[Int],
    mut frames_pos: List[Int],
    mut frames_undo: List[Int],
    mut undo_idx: List[Int],
    mut undo_val: List[Int],
    mut budget: MatchBudget,
) raises -> Optional[VMRunResult]:
    if (
        endpos < 0
        or endpos > decoded.length
        or start_pos < 0
        or start_pos > endpos
    ):
        match_error("invalid match region")
    if len(slots) != len(initial_slots):
        slots.clear()
        for i in range(len(initial_slots)):
            slots.append(initial_slots[i])
    else:
        for i in range(len(initial_slots)):
            slots[i] = initial_slots[i]
    if len(frames_pc) > 0:
        frames_pc.clear()
    if len(frames_pos) > 0:
        frames_pos.clear()
    if len(frames_undo) > 0:
        frames_undo.clear()
    if len(undo_idx) > 0:
        undo_idx.clear()
    if len(undo_val) > 0:
        undo_val.clear()
    var pc = start_pc
    var pos = start_pos
    while True:
        budget.tick()
        if pc < 0 or pc >= len(program.instructions):
            match_error("invalid bytecode instruction pointer")
        var ins = program.instructions[pc].copy()
        var op = ins.op
        var failed = False
        if op == OP_MATCH:
            if require_full and pos != endpos:
                failed = True
            elif require_end >= 0 and pos != require_end:
                failed = True
            elif require_nonempty and pos == start_pos:
                failed = True
            else:
                var result = VMRunResult()
                result.end_pos = pos
                return result^
        elif op == OP_FAIL:
            failed = True
        elif op == OP_LITERAL:
            if pos < endpos and decoded.codepoints[pos] == ins.arg1:
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_LITERAL_ICASE_UNI:
            if pos < endpos and literal_matches(
                decoded.codepoints[pos], ins.arg1, True, False
            ):
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_LITERAL_ICASE_ASCII:
            if pos < endpos and literal_matches(
                decoded.codepoints[pos], ins.arg1, True, True
            ):
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_ANY:
            if pos < endpos and decoded.codepoints[pos] != 10:
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_ANY_ALL:
            if pos < endpos:
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_CLASS:
            if ins.arg1 < 0 or ins.arg1 >= len(program.classes):
                match_error("invalid class index")
            if pos < endpos and _class_matches(
                program.classes[ins.arg1], decoded.codepoints[pos]
            ):
                pos += 1
                pc += 1
            else:
                failed = True
        elif op == OP_AT:
            if _anchor_matches(
                ins.arg1, ins.arg2 != 0, decoded, pos, endpos
            ):
                pc += 1
            else:
                failed = True
        elif op == OP_JUMP:
            pc = ins.arg1
        elif op == OP_SPLIT:
            frames_pc.append(ins.arg1)
            frames_pos.append(pos)
            frames_undo.append(len(undo_idx))
            pc += 1
        elif op == OP_SAVE_START:
            _set_slot(slots, undo_idx, undo_val, ins.arg1, pos)
            pc += 1
        elif op == OP_SAVE_END:
            _set_slot(slots, undo_idx, undo_val, ins.arg1, pos)
            _set_slot(slots, undo_idx, undo_val, program.last_slot, ins.arg2)
            pc += 1
        elif (
            op == OP_BACKREF
            or op == OP_BACKREF_ICASE_UNI
            or op == OP_BACKREF_ICASE_ASCII
        ):
            var gid = ins.arg1
            if gid < 1 or gid > program.groups:
                match_error("invalid backreference index")
            var start_slot = 2 * (gid - 1)
            var end_slot = start_slot + 1
            _require_slot(slots, start_slot)
            _require_slot(slots, end_slot)
            var group_start = slots[start_slot]
            var group_end = slots[end_slot]
            if group_start < 0 or group_end < 0 or group_end < group_start:
                failed = True
            elif group_end > decoded.length:
                match_error("invalid capture span")
            else:
                var length = group_end - group_start
                if pos + length > endpos:
                    failed = True
                else:
                    var ok = True
                    for k in range(length):
                        var a = decoded.codepoints[group_start + k]
                        var b = decoded.codepoints[pos + k]
                        if op == OP_BACKREF:
                            if a != b:
                                ok = False
                        elif op == OP_BACKREF_ICASE_ASCII:
                            if ascii_lower(a) != ascii_lower(b):
                                ok = False
                        else:
                            if simple_lower(a) != simple_lower(b):
                                ok = False
                        if not ok:
                            break
                    if ok:
                        pos += length
                        pc += 1
                    else:
                        failed = True
        elif op == OP_REPEAT_BEGIN:
            if ins.arg1 < 0 or ins.arg1 >= len(program.repeats):
                match_error("invalid repeat index")
            var info = program.repeats[ins.arg1].copy()
            _set_slot(slots, undo_idx, undo_val, info.count_slot, 0)
            _set_slot(slots, undo_idx, undo_val, info.start_slot, -1)
            pc += 1
        elif op == OP_REPEAT_MARK:
            if ins.arg1 < 0 or ins.arg1 >= len(program.repeats):
                match_error("invalid repeat index")
            var info = program.repeats[ins.arg1].copy()
            _require_slot(slots, info.count_slot)
            _require_slot(slots, info.start_slot)
            var count = slots[info.count_slot] + 1
            _set_slot(slots, undo_idx, undo_val, info.count_slot, count)
            _set_slot(slots, undo_idx, undo_val, info.start_slot, pos)
            pc += 1
        elif op == OP_REPEAT_CHECK:
            if ins.arg1 < 0 or ins.arg1 >= len(program.repeats):
                match_error("invalid repeat index")
            var info = program.repeats[ins.arg1].copy()
            _require_slot(slots, info.count_slot)
            _require_slot(slots, info.start_slot)
            var count = slots[info.count_slot]
            var last_start = slots[info.start_slot]
            var stop_pc = ins.arg2
            var body_pc = pc + 1
            if count >= info.max_rep:
                pc = stop_pc
                continue
            if count > 0 and pos == last_start and count >= info.min_rep:
                pc = stop_pc
                continue
            if info.lazy:
                if count >= info.min_rep:
                    frames_pc.append(body_pc)
                    frames_pos.append(pos)
                    frames_undo.append(len(undo_idx))
                    pc = stop_pc
                    continue
                pc = body_pc
                continue
            else:
                if count >= info.min_rep:
                    frames_pc.append(stop_pc)
                    frames_pos.append(pos)
                    frames_undo.append(len(undo_idx))
                pc = body_pc
                continue
        elif op == OP_ASSERT:
            if ins.arg1 < 0 or ins.arg1 >= len(program.asserts):
                match_error("invalid assertion index")
            var info = program.asserts[ins.arg1].copy()
            if info.direction != 1 and info.direction != -1:
                match_error("invalid assertion direction")
            if info.width < 0:
                match_error("invalid assertion width")
            var sub_success = False
            var sub_pos = pos
            var req_end = -1
            var runnable = True
            if info.direction < 0:
                if pos < info.width:
                    runnable = False
                else:
                    sub_pos = pos - info.width
                    req_end = pos
            if runnable:
                var sub_slots = List[Int]()
                var sub_frames_pc = List[Int]()
                var sub_frames_pos = List[Int]()
                var sub_frames_undo = List[Int]()
                var sub_undo_idx = List[Int]()
                var sub_undo_val = List[Int]()
                var sub_res = _run_vm(
                    program,
                    decoded,
                    info.sub_start,
                    sub_pos,
                    endpos,
                    False,
                    req_end,
                    False,
                    slots,
                    sub_slots,
                    sub_frames_pc,
                    sub_frames_pos,
                    sub_frames_undo,
                    sub_undo_idx,
                    sub_undo_val,
                    budget,
                )
                if sub_res.__bool__():
                    sub_success = True
                    if info.positive:
                        for i in range(len(slots)):
                            var nv = sub_slots[i]
                            if nv != slots[i]:
                                _set_slot(slots, undo_idx, undo_val, i, nv)
            if info.positive:
                if sub_success:
                    pc = info.continue_pc
                    continue
                failed = True
            else:
                if sub_success:
                    failed = True
                else:
                    pc = info.continue_pc
                    continue
        else:
            match_error("unknown VM opcode")
        if failed:
            budget.tick()
            if len(frames_pc) == 0:
                return None
            pc = frames_pc.pop()
            pos = frames_pos.pop()
            var mark = frames_undo.pop()
            _restore_slots(slots, undo_idx, undo_val, mark)
            continue


def _raw_from_result(
    program: Program, start: Int, end_pos: Int, slots: List[Int]
) raises -> RawMatch:
    if program.groups < 0 or program.groups > len(slots) // 2:
        match_error("invalid VM slot index")
    if program.last_slot < 0 or program.last_slot >= len(slots):
        match_error("invalid VM slot index")
    var raw = RawMatch()
    raw.start = start
    raw.end = end_pos
    var spans = List[Int]()
    for g in range(1, program.groups + 1):
        spans.append(slots[2 * (g - 1)])
        spans.append(slots[2 * (g - 1) + 1])
    raw.capture_spans = spans^
    raw.lastindex = slots[program.last_slot]
    return raw^


def match_at_scratch(
    program: Program,
    decoded: DecodedText,
    pos: Int,
    endpos: Int,
    require_full: Bool,
    mut scratch: VMScratch,
    mut budget: MatchBudget,
) raises -> Optional[RawMatch]:
    if pos < 0 or pos > endpos or endpos > decoded.length:
        return None
    _prepare_scratch(scratch, program)
    var result = _run_vm(
        program,
        decoded,
        0,
        pos,
        endpos,
        require_full,
        -1,
        False,
        scratch.initial_slots,
        scratch.slots,
        scratch.frames_pc,
        scratch.frames_pos,
        scratch.frames_undo,
        scratch.undo_idx,
        scratch.undo_val,
        budget,
    )
    if result.__bool__():
        return _raw_from_result(program, pos, result.value().end_pos, scratch.slots)
    return None


def search_first_scratch(
    program: Program,
    decoded: DecodedText,
    search_start: Int,
    endpos: Int,
    must_advance: Bool,
    mut scratch: VMScratch,
    mut budget: MatchBudget,
) raises -> Optional[RawMatch]:
    var start = search_start
    if start < 0:
        start = 0
    var end = endpos
    if end > decoded.length:
        end = decoded.length
    if start > end:
        return None
    _prepare_scratch(scratch, program)
    if must_advance:
        var result = _run_vm(
            program,
            decoded,
            0,
            start,
            end,
            False,
            -1,
            True,
            scratch.initial_slots,
            scratch.slots,
            scratch.frames_pc,
            scratch.frames_pos,
            scratch.frames_undo,
            scratch.undo_idx,
            scratch.undo_val,
            budget,
        )
        if result.__bool__():
            return _raw_from_result(
                program, start, result.value().end_pos, scratch.slots
            )
        start += 1
    while start <= end:
        var result = _run_vm(
            program,
            decoded,
            0,
            start,
            end,
            False,
            -1,
            False,
            scratch.initial_slots,
            scratch.slots,
            scratch.frames_pc,
            scratch.frames_pos,
            scratch.frames_undo,
            scratch.undo_idx,
            scratch.undo_val,
            budget,
        )
        if result.__bool__():
            return _raw_from_result(
                program, start, result.value().end_pos, scratch.slots
            )
        start += 1
    return None


def match_at(
    program: Program,
    decoded: DecodedText,
    pos: Int,
    endpos: Int,
    require_full: Bool,
    mut budget: MatchBudget,
) raises -> Optional[RawMatch]:
    var scratch = VMScratch()
    return match_at_scratch(
        program, decoded, pos, endpos, require_full, scratch, budget
    )


def search_first(
    program: Program,
    decoded: DecodedText,
    search_start: Int,
    endpos: Int,
    must_advance: Bool,
    mut budget: MatchBudget,
) raises -> Optional[RawMatch]:
    var scratch = VMScratch()
    return search_first_scratch(
        program, decoded, search_start, endpos, must_advance, scratch, budget
    )
