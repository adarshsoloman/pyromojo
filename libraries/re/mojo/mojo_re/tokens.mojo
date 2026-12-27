"""Regex pattern tokenizer with code-point source positions."""

from std.collections import List

from mojo_re.common import (
    MAX_PATTERN_CODEPOINTS,
    limit_error,
    parse_error,
)
from mojo_re.unicode import codepoint_to_string

comptime TOK_END: Int = 0
comptime TOK_CHAR: Int = 1
comptime TOK_ESCAPE: Int = 2


struct Token(Movable):
    var kind: Int
    var cp: Int
    var pos: Int

    def __init__(out self, kind: Int, cp: Int, pos: Int):
        self.kind = kind
        self.cp = cp
        self.pos = pos


def _is_dec(cp: Int) -> Bool:
    return cp >= 48 and cp <= 57


def _is_hex(cp: Int) -> Bool:
    return (
        (cp >= 48 and cp <= 57)
        or (cp >= 65 and cp <= 70)
        or (cp >= 97 and cp <= 102)
    )


def _is_oct(cp: Int) -> Bool:
    return cp >= 48 and cp <= 55


struct Tokenizer(Movable):
    """Tokenizer mirroring CPython's char / escaped-pair token model."""

    var cps: List[Int]
    var index: Int
    var cur_kind: Int
    var cur_cp: Int
    var cur_pos: Int

    def __init__(out self, cps: List[Int]) raises:
        if len(cps) > MAX_PATTERN_CODEPOINTS:
            limit_error("pattern too long")
        self.cps = cps.copy()
        self.index = 0
        self.cur_kind = TOK_END
        self.cur_cp = -1
        self.cur_pos = 0
        self._load()

    def _load(mut self) raises:
        if self.index >= len(self.cps):
            self.cur_kind = TOK_END
            self.cur_cp = -1
            self.cur_pos = len(self.cps)
            return
        var cp = self.cps[self.index]
        if cp == 92:
            if self.index + 1 >= len(self.cps):
                parse_error(
                    "bad escape (end of pattern) at position " + String(self.index)
                )
            self.cur_kind = TOK_ESCAPE
            self.cur_cp = self.cps[self.index + 1]
            self.cur_pos = self.index
            self.index += 2
        else:
            self.cur_kind = TOK_CHAR
            self.cur_cp = cp
            self.cur_pos = self.index
            self.index += 1

    def is_end(self) -> Bool:
        return self.cur_kind == TOK_END

    def is_char(self, cp: Int) -> Bool:
        return self.cur_kind == TOK_CHAR and self.cur_cp == cp

    def is_escape(self) -> Bool:
        return self.cur_kind == TOK_ESCAPE

    def pos(self) -> Int:
        return self.cur_pos

    def get(mut self) raises -> Token:
        var tok = Token(self.cur_kind, self.cur_cp, self.cur_pos)
        self._load()
        return tok^

    def match_char(mut self, cp: Int) raises -> Bool:
        if self.cur_kind == TOK_CHAR and self.cur_cp == cp:
            self._load()
            return True
        return False

    def seek(mut self, pos: Int) raises:
        if pos < 0 or pos > len(self.cps):
            parse_error("internal tokenizer seek out of range")
        self.index = pos
        self._load()

    def getwhile_dec(mut self, n: Int) raises -> List[Int]:
        var out = List[Int]()
        for _ in range(n):
            if self.cur_kind == TOK_CHAR and _is_dec(self.cur_cp):
                out.append(self.cur_cp)
                self._load()
            else:
                break
        return out^

    def getwhile_hex(mut self, n: Int) raises -> List[Int]:
        var out = List[Int]()
        for _ in range(n):
            if self.cur_kind == TOK_CHAR and _is_hex(self.cur_cp):
                out.append(self.cur_cp)
                self._load()
            else:
                break
        return out^

    def getwhile_oct(mut self, n: Int) raises -> List[Int]:
        var out = List[Int]()
        for _ in range(n):
            if self.cur_kind == TOK_CHAR and _is_oct(self.cur_cp):
                out.append(self.cur_cp)
                self._load()
            else:
                break
        return out^

    def getuntil(mut self, terminator: Int, name: String) raises -> List[Int]:
        var out = List[Int]()
        while True:
            var tok = self.get()
            if tok.kind == TOK_END:
                if len(out) == 0:
                    parse_error("missing " + name)
                parse_error(
                    "missing "
                    + codepoint_to_string(terminator)
                    + ", unterminated name"
                )
            if tok.kind == TOK_CHAR and tok.cp == terminator:
                if len(out) == 0:
                    parse_error("missing " + name)
                break
            if tok.kind == TOK_ESCAPE:
                out.append(92)
                out.append(tok.cp)
            else:
                out.append(tok.cp)
        return out^
