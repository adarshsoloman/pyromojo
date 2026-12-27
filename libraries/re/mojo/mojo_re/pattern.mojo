"""Compiled Pattern type and public matching/splitting/substitution operations."""

from std.collections import List, Dict

from mojo_re.compiler import Program, compile_pattern
from mojo_re.engine import (
    DecodedText,
    MatchBudget,
    RawMatch,
    VMScratch,
    match_at_scratch,
    search_first_scratch,
)
from mojo_re.match_result import Match
from mojo_re.parser import parse_pattern
from mojo_re.replacement import (
    Template,
    append_output,
    expand_into,
    parse_template,
)
from mojo_re.unicode import copy_string


struct Pattern(Movable):
    """Immutable compiled regular expression value."""

    var pattern: String
    var flags: Int
    var groups: Int
    var groupindex: Dict[String, Int]
    var _program: Program
    var _names: List[String]

    def __init__(out self):
        self.pattern = String("")
        self.flags = 0
        self.groups = 0
        self.groupindex = Dict[String, Int]()
        self._program = Program()
        self._names = List[String]()

    def _clamp(self, length: Int, pos: Int, endpos: Int) -> Tuple[Int, Int]:
        var p = pos
        if p < 0:
            p = 0
        elif p > length:
            p = length
        var e = endpos
        if e == -1:
            e = length
        elif e < 0:
            e = 0
        elif e > length:
            e = length
        return (p, e)

    def _make_match(
        self,
        raw: RawMatch,
        decoded: DecodedText,
        text: String,
        pos: Int,
        endpos: Int,
    ) raises -> Match:
        var m = Match()
        var spans = List[Int]()
        spans.append(raw.start)
        spans.append(raw.end)
        for i in range(len(raw.capture_spans)):
            spans.append(raw.capture_spans[i])
        m.spans = spans^
        var texts = List[Optional[String]]()
        texts.append(decoded.slice_codepoints(text, raw.start, raw.end))
        for g in range(1, self.groups + 1):
            var s = raw.capture_spans[2 * (g - 1)]
            var e = raw.capture_spans[2 * (g - 1) + 1]
            if s >= 0 and e >= 0 and e >= s:
                texts.append(decoded.slice_codepoints(text, s, e))
            else:
                texts.append(None)
        m.texts = texts^
        m.names = self._names.copy()
        m.lastindex = raw.lastindex
        m.pos = pos
        m.endpos = endpos
        if raw.lastindex >= 1 and raw.lastindex < len(self._names):
            var name = self._names[raw.lastindex]
            if name.byte_length() > 0:
                m.lastgroup = copy_string(name)
            else:
                m.lastgroup = None
        else:
            m.lastgroup = None
        return m^

    def search(
        self, string: String, pos: Int = 0, endpos: Int = -1
    ) raises -> Optional[Match]:
        var decoded = DecodedText(string)
        var bounds = self._clamp(decoded.length, pos, endpos)
        if bounds[1] < bounds[0]:
            return None
        var budget = MatchBudget()
        var scratch = VMScratch()
        var raw = search_first_scratch(
            self._program, decoded, bounds[0], bounds[1], False, scratch, budget
        )
        if raw.__bool__():
            var m = self._make_match(
                raw.value(), decoded, string, bounds[0], bounds[1]
            )
            return m^
        return None

    def match(
        self, string: String, pos: Int = 0, endpos: Int = -1
    ) raises -> Optional[Match]:
        var decoded = DecodedText(string)
        var bounds = self._clamp(decoded.length, pos, endpos)
        if bounds[1] < bounds[0]:
            return None
        var budget = MatchBudget()
        var scratch = VMScratch()
        var raw = match_at_scratch(
            self._program, decoded, bounds[0], bounds[1], False, scratch, budget
        )
        if raw.__bool__():
            var m = self._make_match(
                raw.value(), decoded, string, bounds[0], bounds[1]
            )
            return m^
        return None

    def fullmatch(
        self, string: String, pos: Int = 0, endpos: Int = -1
    ) raises -> Optional[Match]:
        var decoded = DecodedText(string)
        var bounds = self._clamp(decoded.length, pos, endpos)
        if bounds[1] < bounds[0]:
            return None
        var budget = MatchBudget()
        var scratch = VMScratch()
        var raw = match_at_scratch(
            self._program, decoded, bounds[0], bounds[1], True, scratch, budget
        )
        if raw.__bool__():
            var m = self._make_match(
                raw.value(), decoded, string, bounds[0], bounds[1]
            )
            return m^
        return None

    def finditer(
        self, string: String, pos: Int = 0, endpos: Int = -1
    ) raises -> List[Match]:
        var results = List[Match]()
        var decoded = DecodedText(string)
        var bounds = self._clamp(decoded.length, pos, endpos)
        if bounds[1] < bounds[0]:
            return results^
        var budget = MatchBudget()
        var scratch = VMScratch()
        var search_pos = bounds[0]
        var must_advance = False
        while search_pos <= bounds[1]:
            var raw = search_first_scratch(
                self._program,
                decoded,
                search_pos,
                bounds[1],
                must_advance,
                scratch,
                budget,
            )
            if not raw.__bool__():
                break
            var rstart = raw.value().start
            var rend = raw.value().end
            var m = self._make_match(
                raw.value(), decoded, string, bounds[0], bounds[1]
            )
            results.append(m^)
            search_pos = rend
            must_advance = rend == rstart
        return results^

    def findall(
        self, string: String, pos: Int = 0, endpos: Int = -1
    ) raises -> List[List[String]]:
        var rows = List[List[String]]()
        var decoded = DecodedText(string)
        var bounds = self._clamp(decoded.length, pos, endpos)
        if bounds[1] < bounds[0]:
            return rows^
        var budget = MatchBudget()
        var scratch = VMScratch()
        var search_pos = bounds[0]
        var must_advance = False
        while search_pos <= bounds[1]:
            var raw = search_first_scratch(
                self._program,
                decoded,
                search_pos,
                bounds[1],
                must_advance,
                scratch,
                budget,
            )
            if not raw.__bool__():
                break
            var rstart = raw.value().start
            var rend = raw.value().end
            var m = self._make_match(
                raw.value(), decoded, string, bounds[0], bounds[1]
            )
            var row = List[String]()
            if self.groups == 0:
                row.append(copy_string(m.texts[0].value()))
            else:
                for g in range(1, self.groups + 1):
                    if m.texts[g].__bool__():
                        row.append(copy_string(m.texts[g].value()))
                    else:
                        row.append(String(""))
            rows.append(row^)
            search_pos = rend
            must_advance = rend == rstart
        return rows^

    def split(
        self, string: String, maxsplit: Int = 0
    ) raises -> List[Optional[String]]:
        var parts = List[Optional[String]]()
        if maxsplit < 0:
            parts.append(copy_string(string))
            return parts^
        var decoded = DecodedText(string)
        var end = decoded.length
        var budget = MatchBudget()
        var scratch = VMScratch()
        var search_pos = 0
        var must_advance = False
        var last_end = 0
        var splits = 0
        while search_pos <= end:
            var raw = search_first_scratch(
                self._program, decoded, search_pos, end, must_advance, scratch, budget
            )
            if not raw.__bool__():
                break
            var rstart = raw.value().start
            var rend = raw.value().end
            var m = self._make_match(raw.value(), decoded, string, 0, end)
            var piece = decoded.slice_codepoints(string, last_end, rstart)
            parts.append(piece^)
            if self.groups > 0:
                for g in range(1, self.groups + 1):
                    if m.texts[g].__bool__():
                        parts.append(copy_string(m.texts[g].value()))
                    else:
                        parts.append(None)
            last_end = rend
            splits += 1
            if maxsplit > 0 and splits >= maxsplit:
                break
            search_pos = rend
            must_advance = rend == rstart
        parts.append(decoded.slice_codepoints(string, last_end, end))
        return parts^

    def _subn_impl(
        self, repl: String, string: String, count: Int
    ) raises -> Tuple[String, Int]:
        var template = parse_template(repl, self._names)
        if count < 0:
            return (copy_string(string), 0)
        var decoded = DecodedText(string)
        var end = decoded.length
        var budget = MatchBudget()
        var scratch = VMScratch()
        var out = String("")
        var out_bytes = 0
        var search_pos = 0
        var must_advance = False
        var last_end = 0
        var subs = 0
        while search_pos <= end:
            var raw = search_first_scratch(
                self._program, decoded, search_pos, end, must_advance, scratch, budget
            )
            if not raw.__bool__():
                break
            var rstart = raw.value().start
            var rend = raw.value().end
            var m = self._make_match(raw.value(), decoded, string, 0, end)
            var before = decoded.slice_codepoints(string, last_end, rstart)
            append_output(out, out_bytes, before)
            expand_into(out, out_bytes, template, m.texts)
            last_end = rend
            subs += 1
            if count > 0 and subs >= count:
                break
            search_pos = rend
            must_advance = rend == rstart
        var tail = decoded.slice_codepoints(string, last_end, end)
        append_output(out, out_bytes, tail)
        return (out^, subs)

    def sub(
        self, repl: String, string: String, count: Int = 0
    ) raises -> String:
        var result = self._subn_impl(repl, string, count)
        return copy_string(result[0])

    def subn(
        self, repl: String, string: String, count: Int = 0
    ) raises -> Tuple[String, Int]:
        return self._subn_impl(repl, string, count)


def compile_to_pattern(pattern: String, flags: Int = 0) raises -> Pattern:
    """Parse + compile a pattern String into a reusable Pattern."""
    var parsed = parse_pattern(pattern, flags)
    var program = compile_pattern(parsed)
    var result = Pattern()
    result.pattern = copy_string(pattern)
    result.flags = parsed.flags
    result.groups = parsed.groups
    result.groupindex = parsed.groupindex.copy()
    result._names = parsed.names.copy()
    result._program = program^
    return result^
